"""Определение аппаратных возможностей и локального inference-бэкенда TRIZ DSS.

Модуль не импортирует GUI и тяжёлые ML-библиотеки. Проверка выполняется
кроссплатформенно (Windows/Linux), не ходит в сеть и не изменяет систему.
Основной бэкенд — официальная сборка ``llama.cpp`` (CUDA); интерфейс
``AccelerationBackend`` и реестр ``ACCELERATION_BACKENDS`` позволяют позже
добавить Vulkan/ROCm/Metal без изменения логики выбора режима.
"""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Final, Protocol

LLAMA_TAG: Final[str] = "b13580-cuda-12.4"
MODEL_RELATIVE: Final[Path] = (
    Path("models") / "Qwen3-8B-GGUF" / "Qwen3-8B-Q4_K_M.gguf"
)
EMBEDDER_RELATIVE: Final[Path] = Path("models") / "multilingual-e5-small"
MODEL_EXPECTED_SIZE: Final[int] = 5_027_783_488
MIN_CUDA_VRAM_MB: Final[int] = 6144
MIN_LOCAL_RAM_MB: Final[int] = 8192
MIN_CUDA_DRIVER: Final[dict[str, tuple[int, int]]] = {
    "win32": (551, 0),
    "linux": (550, 0),
}
PROBE_TIMEOUT_SECONDS: Final[float] = 2.0

CPU_ACCELERATION_WARNING: Final[str] = (
    "GPU-ускорение CUDA недоступно. При запуске модели на процессоре время "
    "анализа может значительно увеличиться"
)
INSUFFICIENT_VRAM_WARNING: Final[str] = (
    "Недостаточно видеопамяти для GPU-ускорения локальной модели; "
    "возможен только медленный запуск на процессоре"
)


class HardwareStatus(str, Enum):
    """Итоговый статус готовности локального ИИ на этом компьютере."""

    CUDA_AVAILABLE = "cuda_available"
    CPU_ONLY = "cpu_only"
    INSUFFICIENT_VRAM = "insufficient_vram"
    MODEL_MISSING = "model_missing"
    BACKEND_UNAVAILABLE = "backend_unavailable"


STATUS_LABELS: dict[HardwareStatus, str] = {
    HardwareStatus.CUDA_AVAILABLE: "GPU-ускорение CUDA доступно",
    HardwareStatus.CPU_ONLY: "Доступен только CPU",
    HardwareStatus.INSUFFICIENT_VRAM: "Недостаточно видеопамяти",
    HardwareStatus.MODEL_MISSING: "Локальная модель не установлена",
    HardwareStatus.BACKEND_UNAVAILABLE: "Бэкенд недоступен",
}
CLOUD_CONFIGURED_LABEL: Final[str] = "Облачный провайдер настроен"
CLOUD_NOT_CONFIGURED_LABEL: Final[str] = "Облачный провайдер не настроен"

Runner = Callable[..., Any]


@dataclass(frozen=True)
class AccelerationCapability:
    """Результат проверки одного способа ускорения (CUDA, Vulkan, ROCm, Metal)."""

    backend_id: str
    label: str
    available: bool
    reason: str = ""


@dataclass(frozen=True)
class BackendContext:
    """Данные для probe-функций ускорения без привязки к GUI."""

    llama_cli: Path
    model_path: Path
    gpu_name: str = ""
    driver_version: str = ""
    vram_mb: int | None = None
    system: str = sys.platform
    runner: Runner = subprocess.run
    version_output: str = ""


class AccelerationBackend(Protocol):
    """Расширяемый детектор ускорения для локального inference-бэкенда."""

    backend_id: str
    label: str

    def probe(self, context: BackendContext) -> AccelerationCapability: ...


def _driver_ok(system: str, driver_version: str) -> bool:
    numbers = [int(part) for part in re.findall(r"\d+", driver_version or "")[:2]]
    if not numbers:
        return False
    minimum = MIN_CUDA_DRIVER.get("win32" if system.startswith("win") else "linux", (550, 0))
    if len(numbers) == 1:
        return numbers[0] >= minimum[0]
    return (numbers[0], numbers[1]) >= minimum


def _cuda_artifacts_present(directory: Path) -> bool:
    try:
        names = [item.name.casefold() for item in directory.iterdir()]
    except OSError:
        return False
    joined = " ".join(names)
    has_cuda_kernel = any(
        "ggml-cuda" in name or "ggml_cuda" in name or "cublas" in name
        for name in names
    )
    has_runtime = any(
        "cudart" in name or "cuda" in name and name.endswith((".dll", ".so"))
        for name in names
    )
    return has_cuda_kernel and has_runtime or ("cudart" in joined and "ggml" in joined)


class LlamaCppCudaBackend:
    """Проверка фактической CUDA-совместимости сборки llama.cpp."""

    backend_id = "llama_cpp_cuda"
    label = "llama.cpp CUDA"

    def probe(self, context: BackendContext) -> AccelerationCapability:
        version_says_cuda = bool(
            re.search(r"\bCUDA\b", context.version_output, re.IGNORECASE)
        )
        artifacts = _cuda_artifacts_present(context.llama_cli.parent)
        build_has_cuda = version_says_cuda or artifacts
        if not build_has_cuda:
            return AccelerationCapability(
                self.backend_id,
                self.label,
                False,
                "Сборка llama-cli не содержит CUDA-бэкенд",
            )
        if not context.gpu_name:
            return AccelerationCapability(
                self.backend_id,
                self.label,
                False,
                "Видеокарта NVIDIA не обнаружена",
            )
        if not _driver_ok(context.system, context.driver_version):
            return AccelerationCapability(
                self.backend_id,
                self.label,
                False,
                "Драйвер NVIDIA несовместим с CUDA 12.4 (требуется 550+ Linux / 551+ Windows)",
            )
        if context.vram_mb is None or context.vram_mb < MIN_CUDA_VRAM_MB:
            return AccelerationCapability(
                self.backend_id,
                self.label,
                False,
                "Недостаточно видеопамяти",
            )
        return AccelerationCapability(
            self.backend_id,
            self.label,
            True,
            f"CUDA доступна: {context.gpu_name}, {context.vram_mb} МБ видеопамяти",
        )


ACCELERATION_BACKENDS: dict[str, AccelerationBackend] = {
    "llama_cpp_cuda": LlamaCppCudaBackend(),
}


def register_acceleration_backend(backend: AccelerationBackend) -> None:
    """Зарегистрировать новый детектор ускорения (Vulkan/ROCm/Metal и т. п.)."""
    ACCELERATION_BACKENDS[backend.backend_id] = backend


@dataclass(frozen=True)
class HardwareReport:
    """Снимок аппаратных возможностей и локальных компонентов."""

    system: str
    cpu_count: int
    ram_mb: int | None
    gpu_vendor: str = ""
    gpu_name: str = ""
    driver_version: str = ""
    vram_mb: int | None = None
    cuda_available: bool = False
    cuda_reason: str = ""
    acceleration_backends: tuple[AccelerationCapability, ...] = ()
    backend_name: str = "llama.cpp"
    backend_path: str = ""
    backend_available: bool = False
    backend_cuda_supported: bool = False
    backend_cpu_supported: bool = True
    model_path: str = ""
    model_present: bool = False
    model_size_ok: bool = False
    embedder_present: bool = False
    status: HardwareStatus = HardwareStatus.BACKEND_UNAVAILABLE
    status_text: str = ""
    warnings: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()

    @property
    def local_available(self) -> bool:
        """Можно ли запустить локальную модель хотя бы вручную (GPU или CPU)."""
        return (
            self.backend_available
            and self.model_present
            and (self.cuda_available or self.backend_cpu_supported)
        )

    @property
    def cpu_fallback_available(self) -> bool:
        return (
            self.backend_available
            and self.model_present
            and self.backend_cpu_supported
            and not self.cuda_available
        )

    def local_cpu_warning(self) -> str:
        if self.backend_available and self.model_present and not self.cuda_available:
            if self.status is HardwareStatus.INSUFFICIENT_VRAM:
                return f"{INSUFFICIENT_VRAM_WARNING}. {CPU_ACCELERATION_WARNING}"
            return CPU_ACCELERATION_WARNING
        return ""

    @property
    def default_local_allowed(self) -> bool:
        """Достаточно ли ресурсов, чтобы выбрать локальную модель автоматически."""
        ram_ok = self.ram_mb is None or self.ram_mb >= MIN_LOCAL_RAM_MB
        return (
            self.status is HardwareStatus.CUDA_AVAILABLE
            and self.cuda_available
            and self.model_present
            and self.model_size_ok
            and self.backend_available
            and ram_ok
        )


def _is_windows(system: str) -> bool:
    return system.startswith("win")


def _default_paths(project_root: Path, system: str) -> tuple[Path, Path, Path]:
    llama_cli = (
        project_root / ".local-ai" / "llama.cpp" / LLAMA_TAG / "llama-cli.exe"
        if _is_windows(system)
        else project_root / ".local-ai" / "llama.cpp" / LLAMA_TAG / "llama-cli"
    )
    model = project_root / ".local-ai" / MODEL_RELATIVE
    embedder = project_root / ".local-ai" / "rag" / EMBEDDER_RELATIVE
    return llama_cli, model, embedder


def _windows_ram_mb() -> int | None:
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return None

    class _MemoryStatusEx(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    kernel32 = getattr(windll, "kernel32", None)
    if kernel32 is not None and kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return int(status.ullTotalPhys // (1024 * 1024))
    return None


def _detect_ram_mb(system: str) -> int | None:
    try:
        if _is_windows(system):
            return _windows_ram_mb()
        page_size = os.sysconf("SC_PAGE_SIZE")
        pages = os.sysconf("SC_PHYS_PAGES")
        if isinstance(page_size, int) and isinstance(pages, int) and page_size > 0:
            return int(page_size * pages // (1024 * 1024))
    except (AttributeError, OSError, ValueError):
        return None
    return None


def _run_command(runner: Runner, command: Sequence[str], timeout: float) -> tuple[int, str]:
    try:
        result = runner(
            list(command),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError, ValueError):
        return -1, ""
    code = int(getattr(result, "returncode", 1) or 0)
    stdout = str(getattr(result, "stdout", "") or "")
    stderr = str(getattr(result, "stderr", "") or "")
    return code, (stdout + "\n" + stderr).strip()


def _probe_nvidia(
    runner: Runner, timeout: float
) -> tuple[str, int | None, str, str]:
    """Вернуть (имя GPU, VRAM МБ, версия драйвера, причина отсутствия)."""
    code, output = _run_command(
        runner,
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader,nounits",
        ],
        timeout,
    )
    if code != 0 or not output:
        return "", None, "", "nvidia-smi недоступен или видеокарта NVIDIA не найдена"
    best: tuple[str, int | None, str] = ("", None, "")
    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 3:
            continue
        name = parts[0]
        try:
            vram = int(float(parts[1]))
        except ValueError:
            vram = None
        driver = parts[2]
        if best[1] is None or (vram is not None and vram > best[1]):
            best = (name, vram, driver)
    if not best[0]:
        return "", None, "", "nvidia-smi вернул нераспознанный ответ"
    return best[0], best[1], best[2], ""


def _llama_version(runner: Runner, llama_cli: Path) -> str:
    if not llama_cli.is_file():
        return ""
    code, output = _run_command(runner, [str(llama_cli), "--version"], PROBE_TIMEOUT_SECONDS)
    return output if code == 0 else ""


def _discover_project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def detect_hardware(
    project_root: Path | None = None,
    *,
    llama_cli: Path | None = None,
    model_path: Path | None = None,
    embedder_dir: Path | None = None,
    runner: Runner = subprocess.run,
    system: str | None = None,
    environ: Mapping[str, str] | None = None,
    backend_ids: Sequence[str] | None = None,
) -> HardwareReport:
    """Определить GPU/CUDA/VRAM/файлы модели, не блокируя и не изменяя систему.

    Любые ошибки probe перехватываются: отсутствие CUDA не должно ломать запуск
    приложения. Для тестов можно передать ``runner``, ``system`` и пути.
    """
    del environ  # окружение не требуется и не изменяется
    platform_name = system or sys.platform
    root = Path(project_root) if project_root is not None else _discover_project_root()
    default_llama, default_model, default_embedder = _default_paths(root, platform_name)
    llama_cli = Path(llama_cli) if llama_cli is not None else default_llama
    model_path = Path(model_path) if model_path is not None else default_model
    embedder_dir = Path(embedder_dir) if embedder_dir is not None else default_embedder

    gpu_name, vram_mb, driver_version, gpu_reason = _probe_nvidia(
        runner, PROBE_TIMEOUT_SECONDS
    )
    backend_available = llama_cli.is_file()
    model_present = model_path.is_file()
    model_size_ok = False
    if model_present:
        try:
            model_size_ok = model_path.stat().st_size == MODEL_EXPECTED_SIZE
        except OSError:
            model_size_ok = False
    embedder_present = (embedder_dir / "model.onnx").is_file() or any(
        path.suffix == ".onnx"
        for path in (embedder_dir.glob("*.onnx") if embedder_dir.is_dir() else ())
    )
    version_output = _llama_version(runner, llama_cli) if backend_available else ""

    context = BackendContext(
        llama_cli=llama_cli,
        model_path=model_path,
        gpu_name=gpu_name,
        driver_version=driver_version,
        vram_mb=vram_mb,
        system=platform_name,
        runner=runner,
        version_output=version_output,
    )
    selected_backends = list(backend_ids) if backend_ids is not None else list(
        ACCELERATION_BACKENDS
    )
    capabilities: list[AccelerationCapability] = []
    for backend_id in selected_backends:
        backend = ACCELERATION_BACKENDS.get(backend_id)
        if backend is None:
            continue
        try:
            capability = backend.probe(context)
        except Exception as exc:  # noqa: BLE001 — сбой probe не должен ломать приложение
            capability = AccelerationCapability(
                backend_id, getattr(backend, "label", backend_id), False, str(exc)
            )
        capabilities.append(capability)
    cuda = next((cap for cap in capabilities if cap.backend_id == "llama_cpp_cuda"), None)
    backend_cuda_supported = bool(
        version_output and re.search(r"\bCUDA\b", version_output, re.IGNORECASE)
    ) or _cuda_artifacts_present(llama_cli.parent)
    cuda_available = bool(cuda and cuda.available)

    warnings: list[str] = []
    missing: list[str] = []
    if not backend_available:
        missing.append(f"бэкенд llama-cli: {llama_cli}")
    if not model_present:
        missing.append(f"модель Qwen3-8B Q4_K_M: {model_path}")
    elif not model_size_ok:
        warnings.append(
            "Размер файла модели не совпадает с проверенным (5 027 783 488 байт)."
        )
    if not gpu_name:
        cuda_reason = gpu_reason
    elif cuda is not None:
        cuda_reason = cuda.reason
    else:
        cuda_reason = "Детектор CUDA не зарегистрирован"

    ram_mb = _detect_ram_mb(platform_name)
    if ram_mb is not None and ram_mb < MIN_LOCAL_RAM_MB:
        warnings.append(
            f"Недостаточно оперативной памяти для локальной модели: {ram_mb} МБ "
            f"(рекомендуется не менее {MIN_LOCAL_RAM_MB} МБ)."
        )

    if not backend_available:
        status = HardwareStatus.BACKEND_UNAVAILABLE
    elif not model_present:
        status = HardwareStatus.MODEL_MISSING
    elif cuda_available:
        status = HardwareStatus.CUDA_AVAILABLE
    elif gpu_name and backend_cuda_supported and _driver_ok(platform_name, driver_version) and (
        vram_mb is not None and vram_mb < MIN_CUDA_VRAM_MB
    ):
        status = HardwareStatus.INSUFFICIENT_VRAM
    else:
        status = HardwareStatus.CPU_ONLY

    if status is HardwareStatus.CPU_ONLY and backend_available and model_present:
        warnings.append(CPU_ACCELERATION_WARNING)
    elif status is HardwareStatus.INSUFFICIENT_VRAM:
        warnings.append(INSUFFICIENT_VRAM_WARNING)
        warnings.append(CPU_ACCELERATION_WARNING)
    if (
        not cuda_available
        and cuda_reason
        and status not in {HardwareStatus.BACKEND_UNAVAILABLE, HardwareStatus.MODEL_MISSING}
        and cuda_reason not in " ".join(warnings)
    ):
        warnings.append(cuda_reason)

    return HardwareReport(
        system=platform_name,
        cpu_count=os.cpu_count() or 0,
        ram_mb=ram_mb,
        gpu_vendor="NVIDIA" if gpu_name else "",
        gpu_name=gpu_name,
        driver_version=driver_version,
        vram_mb=vram_mb,
        cuda_available=cuda_available,
        cuda_reason=cuda_reason,
        acceleration_backends=tuple(capabilities),
        backend_path=str(llama_cli),
        backend_available=backend_available,
        backend_cuda_supported=backend_cuda_supported,
        backend_cpu_supported=True,
        model_path=str(model_path),
        model_present=model_present,
        model_size_ok=model_size_ok,
        embedder_present=embedder_present,
        status=status,
        status_text=STATUS_LABELS[status],
        warnings=tuple(dict.fromkeys(warnings)),
        missing=tuple(missing),
    )


def hardware_lines(report: HardwareReport) -> list[str]:
    """Краткие строки для панели «Аппаратная совместимость»."""
    lines = [f"Статус: {report.status_text}"]
    if report.gpu_name:
        vram = f", {report.vram_mb} МБ VRAM" if report.vram_mb is not None else ""
        lines.append(f"Видеокарта: {report.gpu_name}{vram}")
    else:
        lines.append("Видеокарта NVIDIA: не обнаружена")
    if report.driver_version:
        lines.append(f"Драйвер NVIDIA: {report.driver_version}")
    lines.append(
        "Локальный бэкенд: llama.cpp "
        + ("найден" if report.backend_available else "не найден")
    )
    model_state = (
        "найдена, размер проверен"
        if report.model_present and report.model_size_ok
        else ("найдена, размер не совпадает с проверенным" if report.model_present else "не установлена")
    )
    lines.append(f"Модель Qwen3-8B Q4_K_M: {model_state}")
    lines.append(
        "Семантический поиск e5-small: "
        + ("доступен" if report.embedder_present else "отсутствует (будет лексический поиск)")
    )
    cpu = f"Процессор: {report.cpu_count} логических потоков"
    if report.ram_mb is not None:
        cpu += f", ОЗУ {report.ram_mb} МБ"
    lines.append(cpu)
    lines.extend(f"Предупреждение: {warning}" for warning in report.warnings)
    return lines
