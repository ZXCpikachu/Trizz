"""Тесты определения аппаратных возможностей и выбора режима по умолчанию."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from triz_dss.application.local_ai import LLMProvider
from triz_dss.application.mode_policy import (
    MODE_AI,
    MODE_NO_AI,
    choose_default_mode,
    cloud_provider_configured,
)
from triz_dss.infrastructure import hardware
from triz_dss.infrastructure.hardware import (
    CPU_ACCELERATION_WARNING,
    HardwareReport,
    HardwareStatus,
    detect_hardware,
    hardware_lines,
)


def _result(stdout: str = "", stderr: str = "", code: int = 0) -> SimpleNamespace:
    return SimpleNamespace(returncode=code, stdout=stdout, stderr=stderr)


def _runner(
    *,
    gpu: bool = True,
    version: str = "llama.cpp b13580 (CUDA 12.4)",
    gpu_line: str = "NVIDIA GeForce RTX 4060, 8188, 560.94",
    fail: bool = False,
) -> Any:
    calls: list[list[str]] = []

    def run(command: list[str], **_: Any) -> SimpleNamespace:
        calls.append(list(command))
        if fail:
            raise OSError("probe failed")
        if Path(command[0]).name.startswith("nvidia-smi"):
            if not gpu:
                return _result(code=9)
            return _result(stdout=gpu_line + "\n")
        if Path(command[0]).name.startswith("llama-cli"):
            return _result(stdout=version + "\n")
        return _result()

    run.calls = calls  # type: ignore[attr-defined]
    return run


def _project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    llama = tmp_path / "llama-cli"
    llama.write_bytes(b"fake")
    model = tmp_path / "model.gguf"
    model.write_bytes(b"data")
    embedder = tmp_path / "e5"
    embedder.mkdir()
    (embedder / "model.onnx").write_bytes(b"onnx")
    monkeypatch.setattr(hardware, "MODEL_EXPECTED_SIZE", 4)
    return llama, model, embedder


def test_cuda_available_with_compatible_gpu_driver_vram_and_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(),
        system="linux",
    )
    assert report.status is HardwareStatus.CUDA_AVAILABLE
    assert report.cuda_available is True
    assert report.default_local_allowed is True
    assert report.gpu_name == "NVIDIA GeForce RTX 4060"
    assert report.vram_mb == 8188
    assert report.model_size_ok and report.embedder_present
    assert "GPU-ускорение CUDA доступно" in report.status_text


def test_without_gpu_or_cuda_only_manual_cpu_with_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(gpu=False),
        system="linux",
    )
    assert report.status is HardwareStatus.CPU_ONLY
    assert report.cuda_available is False
    assert report.local_available is True
    assert report.default_local_allowed is False
    assert report.local_cpu_warning() == CPU_ACCELERATION_WARNING
    assert "Доступен только CPU" in report.status_text
    assert any("CUDA" in line for line in hardware_lines(report))


def test_gpu_without_cuda_build_is_not_considered_ready(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(version="llama.cpp b13580 (CPU only)"),
        system="linux",
    )
    assert report.status is HardwareStatus.CPU_ONLY
    assert report.cuda_available is False
    assert report.default_local_allowed is False


def test_old_driver_is_incompatible_even_when_gpu_is_visible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(gpu_line="NVIDIA GeForce RTX 3060, 12288, 520.10"),
        system="linux",
    )
    assert report.status is HardwareStatus.CPU_ONLY
    assert report.cuda_available is False
    assert "CUDA" in report.cuda_reason


def test_insufficient_vram_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(gpu_line="NVIDIA GeForce GTX 1650, 4096, 560.94"),
        system="linux",
    )
    assert report.status is HardwareStatus.INSUFFICIENT_VRAM
    assert report.cuda_available is False
    assert report.default_local_allowed is False
    assert "Недостаточно видеопамяти" in report.status_text


def test_missing_model_and_backend_statuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    model.unlink()
    missing_model = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(gpu=False),
        system="linux",
    )
    assert missing_model.status is HardwareStatus.MODEL_MISSING
    assert "Локальная модель не установлена" in missing_model.status_text
    llama.unlink()
    missing_backend = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(gpu=False),
        system="linux",
    )
    assert missing_backend.status is HardwareStatus.BACKEND_UNAVAILABLE
    assert "Бэкенд недоступен" in missing_backend.status_text


def test_probe_errors_do_not_break_detection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)
    report = detect_hardware(
        tmp_path,
        llama_cli=llama,
        model_path=model,
        embedder_dir=embedder,
        runner=_runner(fail=True),
        system="win32",
    )
    assert report.status is HardwareStatus.CPU_ONLY
    assert report.cuda_available is False
    assert report.local_available is True


def test_acceleration_backend_registry_is_extensible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama, model, embedder = _project(tmp_path, monkeypatch)

    class FakeVulkan:
        backend_id = "fake_vulkan"
        label = "Vulkan"

        def probe(self, context: Any) -> hardware.AccelerationCapability:
            return hardware.AccelerationCapability(
                self.backend_id, self.label, False, f"vulkan: {context.gpu_name}"
            )

    hardware.register_acceleration_backend(FakeVulkan())
    try:
        report = detect_hardware(
            tmp_path,
            llama_cli=llama,
            model_path=model,
            embedder_dir=embedder,
            runner=_runner(),
            system="linux",
            backend_ids=["llama_cpp_cuda", "fake_vulkan"],
        )
    finally:
        hardware.ACCELERATION_BACKENDS.pop("fake_vulkan", None)
    assert [item.backend_id for item in report.acceleration_backends] == [
        "llama_cpp_cuda",
        "fake_vulkan",
    ]


def _report(
    *,
    status: HardwareStatus = HardwareStatus.CUDA_AVAILABLE,
    cuda: bool = True,
    local_available: bool = True,
) -> HardwareReport:
    return HardwareReport(
        system="linux",
        cpu_count=8,
        ram_mb=16384,
        backend_available=True,
        model_present=True,
        model_size_ok=True,
        cuda_available=cuda,
        status=status,
        status_text=hardware.STATUS_LABELS[status],
        cuda_reason="" if cuda else "нет CUDA",
    )


def test_mode_policy_prefers_local_only_when_cuda_ready() -> None:
    ready = choose_default_mode(_report())
    assert ready.mode == MODE_AI
    assert ready.provider is LLMProvider.local
    assert ready.applied_default
    cpu = choose_default_mode(_report(status=HardwareStatus.CPU_ONLY, cuda=False))
    assert cpu.mode == MODE_NO_AI
    assert cpu.provider is None
    assert "Без ИИ" in cpu.reason


def test_mode_policy_cloud_requires_explicit_configured_provider() -> None:
    cpu = _report(status=HardwareStatus.CPU_ONLY, cuda=False)
    allowed = choose_default_mode(
        cpu,
        cloud_provider=LLMProvider.deepseek,
        cloud_configured=True,
        cloud_allowed=True,
    )
    assert allowed.mode == MODE_AI
    assert allowed.provider is LLMProvider.deepseek
    blocked = choose_default_mode(
        cpu,
        cloud_provider=LLMProvider.deepseek,
        cloud_configured=True,
        cloud_allowed=False,
    )
    assert blocked.mode == MODE_NO_AI
    missing_key = choose_default_mode(
        cpu,
        cloud_provider=LLMProvider.deepseek,
        cloud_configured=False,
        cloud_allowed=True,
    )
    assert missing_key.mode == MODE_NO_AI


def test_mode_policy_preserves_explicit_user_choice_and_warns() -> None:
    saved_no_ai = choose_default_mode(_report(), saved_mode=MODE_NO_AI)
    assert saved_no_ai.mode == MODE_NO_AI
    assert not saved_no_ai.applied_default
    saved_ai = choose_default_mode(
        _report(status=HardwareStatus.CPU_ONLY, cuda=False),
        saved_mode=MODE_AI,
        saved_provider=LLMProvider.local,
    )
    assert saved_ai.mode == MODE_AI
    assert saved_ai.provider is LLMProvider.local
    assert saved_ai.warning
    cloud = choose_default_mode(
        _report(),
        saved_mode=MODE_AI,
        saved_provider=LLMProvider.opencode_go,
        cloud_configured=False,
    )
    assert cloud.provider is LLMProvider.opencode_go
    assert "ключ API" in cloud.warning
    assert cloud_provider_configured(LLMProvider.deepseek, key_available=False) is False
    assert cloud_provider_configured(LLMProvider.deepseek, key_available=True) is True
    assert cloud_provider_configured(LLMProvider.local, key_available=True) is False
