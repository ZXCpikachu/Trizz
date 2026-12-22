"""Opt-in живой тест локального Qwen3-8B через реальный worker subprocess.

Запускается только при TRIZ_RUN_LIVE_QWEN=1. Использует открытый stdin/stdout,
default max_methods, ранний type=continue round=<из clarification> finish=true,
собственный временный каталог под .local-ai/rag/tmp и удаляет только его.
Постоянные логи, сеть и ключи не используются.
"""

from __future__ import annotations

import ctypes
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TASK = "Как определить направление потока воды внутри трубы, не вскрывая её?"
WORKER = ROOT / "tools" / "triz_gui_worker.py"
LLAMA_CLI = ROOT / ".local-ai" / "llama.cpp" / "b13580-cuda-12.4" / "llama-cli.exe"
TOKENIZER = LLAMA_CLI.with_name("llama-tokenize.exe")
MODEL = ROOT / ".local-ai" / "models" / "Qwen3-8B-GGUF" / "Qwen3-8B-Q4_K_M.gguf"
TMP_ROOT = ROOT / ".local-ai" / "rag" / "tmp"


def _live_env() -> dict[str, str]:
    env = dict(os.environ)
    for key in (
        "OPENCODE_GO_API_KEY",
        "DEEPSEEK_API_KEY",
        "OPENCODE_API_KEY",
        "HF_TOKEN",
        "HUGGING_FACE_HUB_TOKEN",
    ):
        env.pop(key, None)
    paths = [ROOT / ".deps", ROOT / "src", ROOT / "tests", ROOT / "tools"]
    env["PYTHONPATH"] = os.pathsep.join(str(path) for path in paths)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


# --------------------------------------------------------------------------- измерения
# Opt-in измерительный харнесс для живого worker: время, фактические запуски
# llama-cli (по command.json в tmp-каталоге и наблюдаемым PID), токены
# preflight (budget.json/progress), пик рабочего множества (working set) RAM
# дочернего llama-cli и одновременной суммы дерева worker+дети, фоновая и
# пиковая VRAM через nvidia-smi. VRAM — общесистемный показатель устройства;
# разницу нельзя приписывать только процессу worker/llama-cli.

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PROCESS_VM_READ = 0x0010
_TH32CS_SNAPPROCESS = 0x00000002
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", ctypes.c_ulong),
        ("cntUsage", ctypes.c_ulong),
        ("th32ProcessID", ctypes.c_ulong),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", ctypes.c_ulong),
        ("cntThreads", ctypes.c_ulong),
        ("th32ParentProcessID", ctypes.c_ulong),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", ctypes.c_ulong),
        ("szExeFile", ctypes.c_wchar * 260),
    ]


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _win_snapshot_processes() -> dict[int, tuple[int, str]]:
    """Снимок процессов Windows: pid -> (ppid, имя exe) через Toolhelp32."""
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snapshot = kernel32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
    if snapshot in (0, _INVALID_HANDLE_VALUE, None):
        return {}
    processes: dict[int, tuple[int, str]] = {}
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return processes
        while True:
            processes[int(entry.th32ProcessID)] = (
                int(entry.th32ParentProcessID),
                str(entry.szExeFile),
            )
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                break
    finally:
        kernel32.CloseHandle(snapshot)
    return processes


def _win_working_set_bytes(pid: int) -> int | None:
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    psapi = ctypes.windll.psapi  # type: ignore[attr-defined]
    handle = kernel32.OpenProcess(
        _PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, False, int(pid)
    )
    if not handle:
        return None
    try:
        counters = _PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        if not psapi.GetProcessMemoryInfo(
            handle, ctypes.byref(counters), counters.cb
        ):
            return None
        return int(counters.WorkingSetSize)
    finally:
        kernel32.CloseHandle(handle)


def _linux_snapshot_processes() -> dict[int, tuple[int, str]]:
    processes: dict[int, tuple[int, str]] = {}
    proc = Path("/proc")
    if not proc.is_dir():
        return processes
    for item in proc.iterdir():
        if not item.name.isdigit():
            continue
        try:
            stat = (item / "stat").read_text(encoding="utf-8", errors="replace")
            first = stat.find("(")
            last = stat.rfind(")")
            if first < 0 or last < 0:
                continue
            name = stat[first + 1 : last]
            rest = stat[last + 2 :].split()
            processes[int(item.name)] = (int(rest[1]), name)
        except (OSError, IndexError, ValueError):
            continue
    return processes


def _linux_working_set_bytes(pid: int) -> int | None:
    try:
        status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for line in status.splitlines():
        if line.startswith("VmRSS:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    return int(parts[1]) * 1024
                except ValueError:
                    return None
    return None


def _snapshot_processes() -> dict[int, tuple[int, str]]:
    if os.name == "nt":
        return _win_snapshot_processes()
    return _linux_snapshot_processes()


def _working_set_bytes(pid: int) -> int | None:
    if os.name == "nt":
        return _win_working_set_bytes(pid)
    return _linux_working_set_bytes(pid)


def _vram_snapshot() -> dict[str, Any]:
    """Общесистемный снимок VRAM через nvidia-smi (без привязки к процессу)."""
    command = [
        "nvidia-smi",
        "--query-gpu=memory.used,memory.free,utilization.gpu",
        "--format=csv,noheader,nounits",
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"available": False, "error": type(exc).__name__}
    if result.returncode != 0:
        return {"available": False, "error": f"exit={result.returncode}"}
    line = next(
        (part.strip() for part in result.stdout.splitlines() if part.strip()), ""
    )
    if not line:
        return {"available": False, "error": "empty"}
    parts = [part.strip() for part in line.split(",")]
    if len(parts) < 3:
        return {"available": False, "error": "parse"}
    try:
        return {
            "available": True,
            "used_mib": float(parts[0]),
            "free_mib": float(parts[1]),
            "utilization_percent": float(parts[2]),
        }
    except ValueError:
        return {"available": False, "error": "parse"}


class _LiveSampler:
    """Фоновый сэмплер процессов/VRAM/артефактов бюджета во время живого прогона."""

    def __init__(
        self,
        *,
        worker_pid: int,
        job_dir: Path,
        interval_seconds: float,
        vram_interval_seconds: float,
    ) -> None:
        self.worker_pid = int(worker_pid)
        self.job_dir = Path(job_dir)
        self.interval_seconds = max(0.05, float(interval_seconds))
        self.vram_interval_seconds = max(0.25, float(vram_interval_seconds))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._vram_thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._sample_times: list[float] = []
        self._peak_tree_working_set = 0
        self._peak_llama_working_set = 0
        self._peak_worker_working_set = 0
        self._llama_pids: set[int] = set()
        self._tokenize_pids: set[int] = set()
        self._max_llama_processes = 0
        self._budgets: dict[str, dict[str, Any]] = {}
        self._commands: set[str] = set()
        self._vram_peak_used: float | None = None
        self._vram_min_free: float | None = None
        self._vram_max_util: float | None = None
        self._vram_samples = 0
        self._vram_errors: list[str] = []
        self._vram_times: list[float] = []

    def start(self) -> None:
        self._thread = threading.Thread(target=self._sample_loop, daemon=True)
        self._vram_thread = threading.Thread(target=self._vram_loop, daemon=True)
        self._thread.start()
        self._vram_thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in (self._thread, self._vram_thread):
            if thread is not None:
                thread.join(timeout=10)
        self._scan_budget_files()

    def _scan_budget_files(self) -> None:
        llm_root = self.job_dir / "llm"
        if not llm_root.is_dir():
            return
        try:
            budget_paths = list(llm_root.glob("*/*/budget.json"))
            command_paths = list(llm_root.glob("*/*/command.json"))
        except OSError:
            return
        for path in command_paths:
            try:
                self._commands.add(path.relative_to(self.job_dir).as_posix())
            except ValueError:
                continue
        for path in budget_paths:
            try:
                key = path.relative_to(self.job_dir).as_posix()
            except ValueError:
                continue
            if key in self._budgets:
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(payload, dict):
                continue
            self._budgets[key] = {
                "stage": str(payload.get("stage") or ""),
                "attempt": payload.get("attempt"),
                "prompt_tokens": payload.get("prompt_tokens"),
                "output_tokens": payload.get("output_tokens"),
                "template_reserve": payload.get("template_reserve"),
                "context_size": payload.get("context_size"),
                "fits": payload.get("fits"),
                "tokenizer_used": payload.get("tokenizer_used"),
                "tokenizer_status": payload.get("tokenizer_status"),
            }

    def _sample_loop(self) -> None:
        while not self._stop.is_set():
            started = time.monotonic()
            processes = _snapshot_processes()
            children: dict[int, list[int]] = {}
            for pid, (ppid, _name) in processes.items():
                children.setdefault(ppid, []).append(pid)
            tree: set[int] = set()
            stack = [self.worker_pid]
            while stack:
                pid = stack.pop()
                if pid in tree:
                    continue
                tree.add(pid)
                stack.extend(children.get(pid, []))
            tree_bytes = 0
            llama_bytes = 0
            llama_now: set[int] = set()
            worker_bytes = 0
            for pid in tree:
                name = processes.get(pid, (0, ""))[1]
                lowered = name.casefold()
                if lowered in {"llama-cli.exe", "llama-cli"}:
                    self._llama_pids.add(pid)
                    llama_now.add(pid)
                elif lowered in {"llama-tokenize.exe", "llama-tokenize"}:
                    self._tokenize_pids.add(pid)
                ws = _working_set_bytes(pid)
                if ws is None:
                    continue
                tree_bytes += ws
                if pid == self.worker_pid:
                    worker_bytes = max(worker_bytes, ws)
                if pid in llama_now:
                    llama_bytes += ws
            with self._lock:
                self._sample_times.append(started)
                self._peak_tree_working_set = max(
                    self._peak_tree_working_set, tree_bytes
                )
                self._peak_llama_working_set = max(
                    self._peak_llama_working_set, llama_bytes
                )
                self._peak_worker_working_set = max(
                    self._peak_worker_working_set, worker_bytes
                )
                self._max_llama_processes = max(
                    self._max_llama_processes, len(llama_now)
                )
            self._scan_budget_files()
            elapsed = time.monotonic() - started
            self._stop.wait(max(0.01, self.interval_seconds - elapsed))

    def _vram_loop(self) -> None:
        while not self._stop.is_set():
            started = time.monotonic()
            sample = _vram_snapshot()
            with self._lock:
                self._vram_times.append(started)
                if sample.get("available"):
                    self._vram_samples += 1
                    used = float(sample["used_mib"])
                    free = float(sample["free_mib"])
                    util = float(sample["utilization_percent"])
                    self._vram_peak_used = (
                        used
                        if self._vram_peak_used is None
                        else max(self._vram_peak_used, used)
                    )
                    self._vram_min_free = (
                        free
                        if self._vram_min_free is None
                        else min(self._vram_min_free, free)
                    )
                    self._vram_max_util = (
                        util
                        if self._vram_max_util is None
                        else max(self._vram_max_util, util)
                    )
                else:
                    error = str(sample.get("error") or "error")
                    if error not in self._vram_errors:
                        self._vram_errors.append(error)
            elapsed = time.monotonic() - started
            self._stop.wait(max(0.05, self.vram_interval_seconds - elapsed))

    @staticmethod
    def _gaps(times: list[float]) -> dict[str, float] | None:
        if len(times) < 2:
            return None
        gaps = [b - a for a, b in pairwise(times)]
        return {
            "min": round(min(gaps), 4),
            "max": round(max(gaps), 4),
            "mean": round(sum(gaps) / len(gaps), 4),
        }

    def summary(self) -> dict[str, Any]:
        with self._lock:
            times = list(self._sample_times)
            vram_times = list(self._vram_times)
            duration = (times[-1] - times[0]) if len(times) >= 2 else 0.0
            vram_duration = (
                (vram_times[-1] - vram_times[0]) if len(vram_times) >= 2 else 0.0
            )
            budgets = sorted(
                (dict(value, path=key) for key, value in self._budgets.items()),
                key=lambda item: str(item.get("path") or ""),
            )
            commands = sorted(self._commands)
            return {
                "sampling": {
                    "process_target_interval_seconds": self.interval_seconds,
                    "process_samples": len(times),
                    "process_observed_hz": (
                        round(len(times) / duration, 3) if duration > 0 else None
                    ),
                    "process_gaps_seconds": self._gaps(times),
                    "vram_target_interval_seconds": self.vram_interval_seconds,
                    "vram_samples": len(vram_times),
                    "vram_observed_hz": (
                        round(len(vram_times) / vram_duration, 3)
                        if vram_duration > 0
                        else None
                    ),
                    "vram_gaps_seconds": self._gaps(vram_times),
                },
                "memory_mib": {
                    "peak_llama_cli_working_set": round(
                        self._peak_llama_working_set / (1024 * 1024), 2
                    ),
                    "peak_worker_own_working_set": round(
                        self._peak_worker_working_set / (1024 * 1024), 2
                    ),
                    "peak_simultaneous_tree_working_set": round(
                        self._peak_tree_working_set / (1024 * 1024), 2
                    ),
                    "llama_cli_unique_pids_observed": len(self._llama_pids),
                    "llama_cli_max_simultaneous_processes": self._max_llama_processes,
                    "llama_tokenize_unique_pids_observed": len(self._tokenize_pids),
                },
                "llama_cli_invocations": {
                    "command_files_observed": len(commands),
                    "budget_files_observed": len(budgets),
                    "commands_paths": commands,
                    "budgets": budgets,
                },
                "vram": {
                    "peak_used_mib": self._vram_peak_used,
                    "min_free_mib": self._vram_min_free,
                    "max_utilization_percent": self._vram_max_util,
                    "samples": self._vram_samples,
                    "errors": self._vram_errors,
                },
                "notes": [
                    (
                        "RAM: working set по Toolhelp/psapi (Windows) или VmRSS (Linux); "
                        "пик дерева — максимум одновременной суммы, не сумма разновременных пиков."
                    ),
                    (
                        "VRAM: nvidia-smi показывает всё устройство, включая другие процессы; "
                        "разницу нельзя приписывать только worker/llama-cli."
                    ),
                    (
                        "Процессы и файлы бюджета опрашиваются с указанным интервалом; "
                        "очень короткие запуски между выборками могут не наблюдаться."
                    ),
                    (
                        "Число вызовов llama-cli: command.json (запуск после preflight) "
                        "и уникальные PID llama-cli; budget.json даёт preflight-токены."
                    ),
                ],
            }


def test_live_qwen_worker_tube_with_continue_finish_true(
    capsys: pytest.CaptureFixture[str],
) -> None:
    if os.environ.get("TRIZ_RUN_LIVE_QWEN") != "1":
        pytest.skip("живой Qwen-тест включается только TRIZ_RUN_LIVE_QWEN=1")
    missing = [
        str(path.name)
        for path in (WORKER, LLAMA_CLI, TOKENIZER, MODEL)
        if not path.is_file()
    ]
    if missing:
        pytest.skip("нет локальных компонентов Qwen: " + ", ".join(missing))

    timeout = float(os.environ.get("TRIZ_LIVE_QWEN_TIMEOUT", "420"))
    request_id = f"live-{uuid.uuid4().hex[:12]}"
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    job_dir = TMP_ROOT / request_id
    job_dir.mkdir(parents=True, exist_ok=False)
    background_vram = _vram_snapshot()
    started = time.monotonic()
    process: subprocess.Popen[str] | None = None
    sampler: _LiveSampler | None = None
    sampler_summary: dict[str, Any] | None = None
    stderr_chunks: list[str] = []
    messages: list[dict[str, Any]] = []
    result_payload: dict[str, Any] | None = None
    error_payload: dict[str, Any] | None = None
    cancelled = False
    continue_sent = False
    clarification_rounds: list[int] = []
    stdout_invalid_lines = 0
    deadline = started + timeout
    exit_code: int | None = None
    try:
        process = subprocess.Popen(
            [sys.executable, "-X", "utf8", "-u", str(WORKER)],
            cwd=str(ROOT),
            env=_live_env(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        assert process.stdin is not None and process.stdout is not None
        assert process.stderr is not None
        sampler = _LiveSampler(
            worker_pid=process.pid,
            job_dir=job_dir,
            interval_seconds=float(
                os.environ.get("TRIZ_LIVE_QWEN_SAMPLE_INTERVAL", "0.25")
            ),
            vram_interval_seconds=float(
                os.environ.get("TRIZ_LIVE_QWEN_VRAM_INTERVAL", "1.0")
            ),
        )
        sampler.start()

        def read_stdout() -> None:
            assert process is not None and process.stdout is not None
            for line in process.stdout:
                stdout_queue.put(line)

        def read_stderr() -> None:
            assert process is not None and process.stderr is not None
            stderr_chunks.append(process.stderr.read())

        stdout_queue: queue.Queue[str | None] = queue.Queue()
        reader = threading.Thread(target=read_stdout, daemon=True)
        stderr_reader = threading.Thread(target=read_stderr, daemon=True)
        reader.start()
        stderr_reader.start()
        request = {
            "type": "analyze",
            "id": request_id,
            "task": TASK,
            "retrieval_mode": "lexical",
            "tmp_dir": str(job_dir),
            "provider": "local",
        }
        process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
        process.stdin.flush()
        while time.monotonic() < deadline:
            remaining = max(0.05, deadline - time.monotonic())
            try:
                line = stdout_queue.get(timeout=remaining)
            except queue.Empty:
                break
            if line is None:
                break
            cleaned = line.strip()
            if not cleaned:
                continue
            try:
                message = json.loads(cleaned)
            except json.JSONDecodeError:
                stdout_invalid_lines += 1
                continue
            if not isinstance(message, dict):
                stdout_invalid_lines += 1
                continue
            messages.append(message)
            mtype = message.get("type")
            if mtype == "clarification":
                round_no = int(message.get("round") or 1)
                clarification_rounds.append(round_no)
                if not continue_sent:
                    continue_message = {
                        "type": "continue",
                        "id": request_id,
                        "round": round_no,
                        "finish": True,
                    }
                    process.stdin.write(
                        json.dumps(continue_message, ensure_ascii=False) + "\n"
                    )
                    process.stdin.flush()
                    continue_sent = True
            elif mtype == "result":
                result_payload = message.get("result")
                break
            elif mtype == "error":
                error_payload = message
                break
            elif mtype == "cancelled":
                cancelled = True
                break
        else:
            raise AssertionError("живой worker не завершился до deadline")
        if result_payload is None and error_payload is None and not cancelled:
            raise AssertionError("живой worker закрыл stdout без result/error/cancelled")
        try:
            process.stdin.close()
        except OSError:
            pass
        try:
            exit_code = process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                exit_code = process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                exit_code = process.wait(timeout=5)
        reader.join(timeout=5)
        stderr_reader.join(timeout=5)
    finally:
        if process is not None and process.poll() is None:
            try:
                process.stdin.close() if process.stdin is not None else None
            except OSError:
                pass
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        if sampler is not None:
            sampler.stop()
            sampler_summary = sampler.summary()
        shutil.rmtree(job_dir, ignore_errors=True)

    elapsed = round(time.monotonic() - started, 3)
    assert error_payload is None, (
        "живой worker вернул ошибку: "
        f"{error_payload.get('code') if error_payload else ''} "
        f"{error_payload.get('message') if error_payload else ''}"
    )
    assert not cancelled, "живой worker был отменён"
    assert isinstance(result_payload, dict), "живой worker не прислал result"
    methods = result_payload.get("methods") or []
    assert 1 <= len(methods) <= 4
    statuses: dict[str, int] = {}
    for method in methods:
        feasibility = method.get("feasibility")
        assert isinstance(feasibility, dict), "у метода нет результата аудита ограничений"
        status = str(feasibility.get("status") or "")
        statuses[status] = statuses.get(status, 0) + 1
    from triz_dss.application.local_ai import (
        LocalAIResult,
        RecommendationStatus,
        build_answer_summary,
        build_method_ratings,
    )

    result = LocalAIResult.model_validate(result_payload)
    rows = build_method_ratings(result.methods, {}, {})
    by_id = {item.id: item for item in result.methods}
    summary = build_answer_summary(by_id, rows, {})
    viable = [row for row in rows if row.status is not RecommendationStatus.excluded]
    if not viable:
        assert "Все представленные варианты отклонены" in summary
        assert "Первый шаг —" not in summary
    else:
        first = viable[0]
        assert first.name in summary
        if first.status is RecommendationStatus.conditional:
            assert "сначала уточните" in summary and "Первый шаг —" not in summary
        else:
            assert by_id[first.method_id].steps[0] in summary
            assert "Проверка —" in summary
    prompt_tokens_by_stage: dict[str, int] = {}
    prompt_tokens_total = 0
    progress_messages = [
        message for message in messages if message.get("type") == "progress"
    ]
    for message in progress_messages:
        match = re.search(r"токенов промпта:\s*(\d+)", str(message.get("message") or ""))
        if match is None:
            continue
        tokens = int(match.group(1))
        stage = str(message.get("stage") or "unknown")
        prompt_tokens_by_stage[stage] = prompt_tokens_by_stage.get(stage, 0) + tokens
        prompt_tokens_total += tokens
    stderr_text = "".join(stderr_chunks)
    stage_meta = result_payload.get("stage_meta") or {}
    stage_total_attempts = {
        stage: (stage_meta.get(stage) or {}).get("total_attempts")
        or (stage_meta.get(stage) or {}).get("attempts")
        for stage in ("analysis", "selection", "application", "critique")
    }
    metrics = {
        "elapsed_seconds": elapsed,
        "result_elapsed_seconds": result_payload.get("elapsed_seconds"),
        "methods_count": len(methods),
        "feasibility_statuses": statuses,
        "clarification_rounds": clarification_rounds,
        "continue_sent": continue_sent,
        "stage_attempts": {
            stage: (stage_meta.get(stage) or {}).get("attempts")
            for stage in ("analysis", "selection", "application", "critique")
        },
        "stage_total_attempts": stage_total_attempts,
        "stage_total_attempts_sum": sum(
            int(value or 0) for value in stage_total_attempts.values()
        ),
        "prompt_tokens_total": prompt_tokens_total,
        "prompt_tokens_by_stage": prompt_tokens_by_stage,
        "background_vram_before_start": background_vram,
        "measurements": sampler_summary,
        "stderr_chars": len(stderr_text),
        "stdout_invalid_lines": stdout_invalid_lines,
        "worker_exit_code": exit_code,
        "answers_used": result_payload.get("answers_used"),
    }
    captured = capsys.readouterr()
    print("LIVE_QWEN_METRICS " + json.dumps(metrics, ensure_ascii=False))
    assert continue_sent, "ожидался раунд уточнений и type=continue finish=true"
    assert isinstance(result_payload.get("methods"), list)
    assert not job_dir.exists(), "собственный временный каталог должен быть удалён"
    assert "LIVE_QWEN_METRICS" not in captured.err
