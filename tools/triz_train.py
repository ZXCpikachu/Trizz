#!/usr/bin/env python3
"""Локальное экспериментальное QLoRA-обучение Qwen3-8B (вне TRIZ DSS).

Модель: публичный Qwen3-8B в NF4 bitsandbytes safetensors (по умолчанию
unsloth/Qwen3-8B-bnb-4bit, закреплённая ревизия), без remote code и без GGUF.
Адаптер: LoRA r=4 только для q_proj/v_proj последних слоёв, gradient
checkpointing, batch 1, loss только по токенам ответа, фиксированный seed.
Первый шаг проверяет градиенты и видеопамять; затем обучение по эпохам
(один optimizer на все эпохи, перемешивание seed + номер эпохи) на выбранном
числе примеров. Сравнивается eval до/после, сохраняется только адаптер,
загрузка адаптера проверяется отдельным запуском.

Код не входит в приложение TRIZ DSS и не импортируется им. Все файлы
(модель, кэши, адаптер, метрики) должны находиться в F:/triz/.local-ai.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import random
import re
import struct
import sys
import time
from pathlib import Path
from typing import Any

MODEL_FILES = [
    "config.json",
    "generation_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "chat_template.jinja",
    "added_tokens.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
    "model.safetensors",
]
REQUIRED_MODEL_FILES = [
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "chat_template.jinja",
    "model.safetensors",
]
EXIT_NO_GPU = 3
EXIT_LENGTH = 66
EXIT_SMOKE = 65
EXIT_OOM = 75


def log(message: str) -> None:
    print(f"[triz-train] {message}", flush=True)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            messages = record.get("messages")
            if not isinstance(messages, list) or [m.get("role") for m in messages] != [
                "system",
                "user",
                "assistant",
            ]:
                raise ValueError(f"{path}:{line_no}: expected system/user/assistant messages")
            if not isinstance(record.get("expected"), dict):
                raise TypeError(f"{path}:{line_no}: expected metadata is missing")
            records.append(record)
    if not records:
        raise ValueError(f"No records in {path}")
    return records


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected integer, got {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be >= 1")
    return parsed


def epoch_seed(seed: int, epoch_index: int) -> int:
    """Seed перемешивания для эпохи с нулевым индексом: seed + epoch_index."""
    if epoch_index < 0:
        raise ValueError("epoch_index must be >= 0")
    return seed + epoch_index


def build_epoch_order(example_count: int, seed: int, epoch_index: int) -> list[int]:
    """Воспроизводимая перестановка всех индексов примеров для одной эпохи."""
    if example_count < 1:
        raise ValueError("example_count must be >= 1")
    order = list(range(example_count))
    random.Random(epoch_seed(seed, epoch_index)).shuffle(order)
    return order


def validate_run_limits(
    *,
    epochs: int,
    max_train: int,
    trainable_layers: int,
    eval_limit: int,
    total_train: int,
    total_eval: int,
    total_layers: int,
) -> None:
    if epochs < 1 or epochs > 100:
        raise ValueError(f"--epochs must be in [1, 100], got {epochs}")
    if max_train < 1 or max_train > total_train:
        raise ValueError(f"--max-train must be in [1, {total_train}], got {max_train}")
    if eval_limit < 1 or eval_limit > total_eval:
        raise ValueError(f"--eval-limit must be in [1, {total_eval}], got {eval_limit}")
    if trainable_layers < 1 or trainable_layers > total_layers:
        raise ValueError(
            f"--trainable-layers must be in [1, {total_layers}], got {trainable_layers}"
        )


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_model_dir(model_dir: Path) -> dict[str, Any]:
    if not model_dir.is_dir():
        raise ValueError(f"Model directory not found: {model_dir}")
    gguf_files = [str(p) for p in model_dir.rglob("*.gguf")]
    if gguf_files:
        raise ValueError(f"GGUF files are not allowed in this QLoRA path: {gguf_files[:3]}")
    for name in REQUIRED_MODEL_FILES:
        if not (model_dir / name).is_file():
            raise ValueError(f"Required model file is missing: {model_dir / name}")
    config = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
    if "auto_map" in config:
        raise ValueError("Model config contains auto_map: remote code is not allowed")
    architectures = config.get("architectures") or []
    if "Qwen3ForCausalLM" not in architectures or config.get("model_type") != "qwen3":
        raise ValueError(
            f"Unsupported model: architectures={architectures}, model_type={config.get('model_type')}"
        )
    quant = config.get("quantization_config") or {}
    if (
        quant.get("quant_method") != "bitsandbytes"
        or not quant.get("load_in_4bit")
        or quant.get("bnb_4bit_quant_type") != "nf4"
    ):
        raise ValueError(f"Model is not a bitsandbytes 4bit NF4 checkpoint: {quant}")
    safetensors_path = model_dir / "model.safetensors"
    with safetensors_path.open("rb") as handle:
        head = handle.read(8)
    if head.startswith(b"GGUF"):
        raise ValueError("model.safetensors is actually GGUF")
    header_len = struct.unpack("<Q", head)[0]
    if not 0 < header_len < 100_000_000:
        raise ValueError(f"Unexpected safetensors header size: {header_len}")
    return {
        "config": config,
        "model_type": config.get("model_type"),
        "architectures": architectures,
        "num_hidden_layers": int(config.get("num_hidden_layers", 0)),
        "hidden_size": int(config.get("hidden_size", 0)),
        "quantization_config": quant,
        "safetensors_bytes": safetensors_path.stat().st_size,
    }


def download_model(args: argparse.Namespace) -> int:
    from huggingface_hub import snapshot_download

    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    path = snapshot_download(
        repo_id=args.repo_id,
        revision=args.revision,
        local_dir=str(model_dir),
        allow_patterns=MODEL_FILES,
        local_files_only=bool(args.offline),
        max_workers=4,
    )
    info = validate_model_dir(Path(path))
    files = []
    for name in sorted(p.name for p in Path(path).iterdir() if p.is_file()):
        files.append({"name": name, "bytes": (Path(path) / name).stat().st_size})
    payload = {
        "repo_id": args.repo_id,
        "revision": args.revision,
        "model_dir": str(Path(path)),
        "seconds": round(time.time() - started, 2),
        "offline": bool(args.offline),
        "files": files,
        "num_hidden_layers": info["num_hidden_layers"],
        "safetensors_bytes": info["safetensors_bytes"],
    }
    if args.out_dir:
        write_json(Path(args.out_dir) / "download.json", payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def _tokenize_examples(
    tokenizer: Any,
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    examples: list[dict[str, Any]] = []
    for record in records:
        messages = record["messages"]
        prompt_messages = [m for m in messages if m["role"] != "assistant"]
        prompt_text = tokenizer.apply_chat_template(
            prompt_messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        full_text = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=False,
            enable_thinking=False,
        )
        prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
        full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]
        if full_ids[: len(prompt_ids)] != prompt_ids:
            raise RuntimeError(f"Prompt is not a prefix of the full chat for {record['rule_id']}")
        labels = [-100] * len(prompt_ids) + full_ids[len(prompt_ids) :]
        answer_tokens = len(full_ids) - len(prompt_ids)
        if answer_tokens <= 0:
            raise RuntimeError(f"Empty answer tokens for {record['rule_id']}")
        examples.append(
            {
                "id": record["rule_id"],
                "expected": record["expected"],
                "prompt_ids": prompt_ids,
                "full_ids": full_ids,
                "labels": labels,
                "answer_tokens": answer_tokens,
                "prompt_chars": len(prompt_text),
            }
        )
    return examples


def _parse_prediction(text: str) -> dict[str, Any]:
    number = None
    match = re.search(
        r"(?i)\bпри[её]м(?:а|у|ом|е)?\s*(?:№\s*)?0*(\d{1,2})\b",
        text,
    )
    if match is None:
        match = re.search(r"(?i)\bP\s*[-–—]?\s*0*(\d{1,2})\b", text)
    if match is not None:
        value = int(match.group(1))
        if 1 <= value <= 40:
            number = value
    name_match = re.search(r"«([^»]{2,80})»", text)
    name = name_match.group(1).strip() if name_match else None
    return {"number": number, "quoted_name": name}


def _cuda_memory_mib(torch: Any) -> dict[str, float]:
    free, total = torch.cuda.mem_get_info()
    return {
        "allocated_mib": round(torch.cuda.memory_allocated() / 1048576, 1),
        "reserved_mib": round(torch.cuda.memory_reserved() / 1048576, 1),
        "peak_allocated_mib": round(torch.cuda.max_memory_allocated() / 1048576, 1),
        "free_mib": round(free / 1048576, 1),
        "total_mib": round(total / 1048576, 1),
    }


def _load_base_model(
    model_dir: Path,
    compute_dtype: Any,
) -> Any:
    import torch
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(
        str(model_dir),
        device_map={"": 0},
        torch_dtype=compute_dtype,
        attn_implementation="sdpa",
        local_files_only=True,
        trust_remote_code=False,
        low_cpu_mem_usage=True,
    )
    first_q_proj = model.model.layers[0].self_attn.q_proj
    if first_q_proj.weight.dtype != torch.uint8:
        raise RuntimeError(
            "Base model was not loaded as a 4bit NF4 bitsandbytes checkpoint: "
            f"q_proj weight dtype is {first_q_proj.weight.dtype}"
        )
    return model


def _attach_lora(
    model: Any,
    num_layers: int,
    lora_r: int,
    lora_alpha: int,
    compute_dtype: Any,
) -> Any:
    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    config = model.config
    total_layers = int(config.num_hidden_layers)
    start = max(0, total_layers - num_layers)
    if start >= total_layers:
        raise ValueError("No layers selected for LoRA")
    pattern = (
        r"model\.layers\.(" + "|".join(str(i) for i in range(start, total_layers)) + r")"
        r"\.self_attn\.(q_proj|v_proj)"
    )
    lora_config = LoraConfig(
        r=lora_r,
        lora_alpha=lora_alpha,
        lora_dropout=0.0,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=pattern,
    )
    model = prepare_model_for_kbit_training(
        model,
        use_gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
    )
    # prepare_model_for_kbit_training переводит все незаквантованные float-параметры
    # (embed_tokens, lm_head, нормы) в fp32: на 8 ГБ это удваивает embed/lm_head
    # (+2374 MiB) и вытесняет расчёт в общую память Windows. Возвращаем замороженным
    # частям исходный dtype (bf16), как в checkpoint; LoRA-параметры создаются ниже.
    model.get_input_embeddings().to(compute_dtype)
    model.get_output_embeddings().to(compute_dtype)
    for module in model.modules():
        if isinstance(module, torch.nn.LayerNorm) or "RMSNorm" in type(module).__name__:
            module.to(compute_dtype)
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    model = get_peft_model(model, lora_config)
    model.config.use_cache = False
    expected = {
        f"model.layers.{i}.self_attn.{proj}"
        for i in range(start, total_layers)
        for proj in ("q_proj", "v_proj")
    }
    adapted: set[str] = set()
    for name, _module in model.named_modules():
        marker = ".lora_A"
        if marker in name:
            base = name.split(marker, 1)[0].removeprefix("base_model.model.")
            adapted.add(base)
    if adapted != expected:
        raise RuntimeError(f"Unexpected LoRA modules: missing={expected - adapted}, extra={adapted - expected}")
    trainable_names = [n for n, p in model.named_parameters() if p.requires_grad]
    if not trainable_names or any("lora_" not in name for name in trainable_names):
        raise RuntimeError("Only LoRA parameters must be trainable")
    return model


def _set_eval_generation_mode(model: Any) -> None:
    model.eval()
    model.gradient_checkpointing_disable()
    model.config.use_cache = True


def _set_training_mode(model: Any) -> None:
    model.train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.config.use_cache = False


def _answer_loss(model: Any, example: dict[str, Any], torch: Any) -> Any:
    """Loss причинной LM только по токенам ответа без полных logits по промпту."""
    base_lm = model.base_model.model
    input_ids = torch.tensor([example["full_ids"]], device="cuda", dtype=torch.long)
    labels_1d = torch.tensor(example["labels"], device="cuda", dtype=torch.long)
    positions = (labels_1d != -100).nonzero(as_tuple=False).flatten()
    hidden_positions = positions - 1
    if int(hidden_positions.min()) < 0:
        raise RuntimeError("Answer positions must have a preceding token for causal LM loss")
    targets = labels_1d.index_select(0, positions)
    outputs = base_lm.model(
        input_ids=input_ids,
        attention_mask=torch.ones_like(input_ids),
        use_cache=False,
    )
    hidden = outputs.last_hidden_state[0].index_select(0, hidden_positions)
    lm_head = base_lm.lm_head
    logits = lm_head(hidden.to(lm_head.weight.dtype))
    return torch.nn.functional.cross_entropy(logits.float(), targets)


def _evaluate_loss(model: Any, examples: list[dict[str, Any]], torch: Any) -> dict[str, Any]:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    per_example: list[dict[str, Any]] = []
    with torch.no_grad():
        for example in examples:
            loss_value = float(_answer_loss(model, example, torch).detach().float().cpu())
            if not math.isfinite(loss_value):
                raise RuntimeError(f"Non-finite eval loss for {example['id']}: {loss_value}")
            total_loss += loss_value * example["answer_tokens"]
            total_tokens += example["answer_tokens"]
            per_example.append(
                {
                    "id": example["id"],
                    "loss": round(loss_value, 6),
                    "answer_tokens": example["answer_tokens"],
                }
            )
            del loss_value
    return {
        "loss": round(total_loss / max(1, total_tokens), 6),
        "answer_tokens": total_tokens,
        "examples": per_example,
    }


def _evaluate_generation(
    model: Any,
    tokenizer: Any,
    examples: list[dict[str, Any]],
    max_new_tokens: int,
    torch: Any,
) -> dict[str, Any]:
    _set_eval_generation_mode(model)
    results: list[dict[str, Any]] = []
    exact_matches = 0
    number_matches = 0
    rule_id_matches = 0
    with torch.no_grad():
        for example in examples:
            input_ids = torch.tensor([example["prompt_ids"]], device="cuda", dtype=torch.long)
            output = model.generate(
                input_ids=input_ids,
                attention_mask=torch.ones_like(input_ids),
                max_new_tokens=max_new_tokens,
                do_sample=False,
                num_beams=1,
                use_cache=True,
                pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )
            generated_ids = output[0, len(example["prompt_ids"]) :].tolist()
            text = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
            parsed = _parse_prediction(text)
            expected = example["expected"]
            number_ok = parsed["number"] == int(expected["principle_number"])
            name_ok = str(expected["principle_name"]).casefold() in text.casefold()
            rule_id_ok = str(expected["rule_id"]) in text
            exact = number_ok and name_ok and rule_id_ok
            exact_matches += int(exact)
            number_matches += int(number_ok)
            rule_id_matches += int(rule_id_ok)
            results.append(
                {
                    "id": example["id"],
                    "expected": expected,
                    "generated": text,
                    "predicted_number": parsed["number"],
                    "number_ok": number_ok,
                    "name_ok": name_ok,
                    "rule_id_ok": rule_id_ok,
                    "exact_match": exact,
                }
            )
            del output, input_ids
    model.config.use_cache = False
    count = len(examples)
    return {
        "examples": count,
        "exact_match": exact_matches,
        "exact_match_rate": round(exact_matches / max(1, count), 4),
        "number_match": number_matches,
        "number_match_rate": round(number_matches / max(1, count), 4),
        "rule_id_match": rule_id_matches,
        "rule_id_match_rate": round(rule_id_matches / max(1, count), 4),
        "results": results,
    }


def _environment_info(torch: Any) -> dict[str, Any]:
    import accelerate
    import bitsandbytes
    import peft
    import transformers

    name = torch.cuda.get_device_name(0)
    capability = torch.cuda.get_device_capability(0)
    free, total = torch.cuda.mem_get_info()
    return {
        "python": sys.version.split()[0],
        "torch": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "transformers": transformers.__version__,
        "peft": peft.__version__,
        "accelerate": accelerate.__version__,
        "bitsandbytes": bitsandbytes.__version__,
        "cuda_available": bool(torch.cuda.is_available()),
        "cuda_device": name,
        "compute_capability": f"{capability[0]}.{capability[1]}",
        "gpu_total_mib": round(total / 1048576, 1),
        "gpu_free_mib_at_start": round(free / 1048576, 1),
        "bf16_supported": bool(torch.cuda.is_bf16_supported()),
    }


def _is_oom(exc: BaseException) -> bool:
    text = f"{type(exc).__name__}: {exc}"
    return "OutOfMemoryError" in type(exc).__name__ or "out of memory" in text.lower()


def train(args: argparse.Namespace) -> int:
    import torch

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    if not torch.cuda.is_available():
        write_json(out_dir / "error.json", {"error": "CUDA is not available", "cpu_fallback": False})
        log("CUDA is not available; CPU fallback is not allowed.")
        return EXIT_NO_GPU

    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)
    random.seed(args.seed)

    model_dir = Path(args.model_dir)
    model_info = validate_model_dir(model_dir)
    tokenizer = _load_tokenizer(model_dir)
    all_train_records = read_jsonl(Path(args.train_jsonl))
    all_eval_records = read_jsonl(Path(args.eval_jsonl))
    validate_run_limits(
        epochs=args.epochs,
        max_train=args.max_train,
        trainable_layers=args.trainable_layers,
        eval_limit=args.eval_limit,
        total_train=len(all_train_records),
        total_eval=len(all_eval_records),
        total_layers=int(model_info["num_hidden_layers"]),
    )
    all_train_ids = [str(record["rule_id"]) for record in all_train_records]
    all_eval_ids = [str(record["rule_id"]) for record in all_eval_records]
    if len(set(all_train_ids)) != len(all_train_ids):
        raise ValueError("Train split contains duplicate rule_id values")
    if len(set(all_eval_ids)) != len(all_eval_ids):
        raise ValueError("Eval split contains duplicate rule_id values")
    if set(all_train_ids) & set(all_eval_ids):
        raise ValueError("Train and eval splits overlap")
    train_records = all_train_records[: args.max_train]
    eval_records = all_eval_records[: args.eval_limit]
    train_examples = _tokenize_examples(tokenizer, train_records)
    eval_examples = _tokenize_examples(tokenizer, eval_records)
    required_seq_len = max(
        ex_len
        for ex_len in [len(ex["full_ids"]) for ex in train_examples + eval_examples]
    )
    max_prompt_len = max(len(ex["prompt_ids"]) for ex in eval_examples)
    lengths = {
        "train_max": max(len(ex["full_ids"]) for ex in train_examples),
        "eval_max": max(len(ex["full_ids"]) for ex in eval_examples),
        "answer_tokens_min": min(ex["answer_tokens"] for ex in train_examples),
        "answer_tokens_max": max(ex["answer_tokens"] for ex in train_examples),
        "required_seq_len": required_seq_len,
        "max_prompt_len": max_prompt_len,
        "max_seq_len": args.max_seq_len,
    }
    if required_seq_len > args.max_seq_len:
        write_json(
            out_dir / "length_error.json",
            {
                "error": "Sequence length exceeds max_seq_len; answers are never truncated",
                **lengths,
            },
        )
        log(
            f"Required sequence length {required_seq_len} exceeds max_seq_len {args.max_seq_len}; "
            "refusing to truncate."
        )
        return EXIT_LENGTH

    env_info = _environment_info(torch)
    config = {
        "seed": args.seed,
        "model_dir": str(model_dir),
        "model_files": sorted(
            p.name for p in model_dir.iterdir() if p.is_file()
        ),
        "model_bytes": model_info["safetensors_bytes"],
        "quantization": {
            "load_in_4bit": True,
            "bnb_4bit_quant_type": "nf4",
            "bnb_4bit_compute_dtype": str(args.compute_dtype),
            "bnb_4bit_use_double_quant": True,
            "lm_head": "bf16 (frozen), as in 4bit NF4 checkpoint",
            "fp32_embedding_cast_reverted": True,
        },
        "lora": {
            "r": args.lora_r,
            "alpha": args.lora_alpha,
            "dropout": 0.0,
            "target_modules": "q_proj,v_proj of last layers",
            "trainable_layers": args.trainable_layers,
            "layer_start": model_info["num_hidden_layers"] - args.trainable_layers,
            "layer_end_inclusive": model_info["num_hidden_layers"] - 1,
        },
        "training": {
            "batch_size": 1,
            "gradient_checkpointing": True,
            "loss_only_on_answer_tokens": True,
            "max_seq_len": args.max_seq_len,
            "max_train_examples": len(train_examples),
            "eval_limit": len(eval_examples),
            "epochs": args.epochs,
            "optimizer_steps": len(train_examples) * args.epochs,
            "shuffle": "random.Random(seed + epoch_index), epoch_index=0..epochs-1",
            "optimizer": "AdamW (single instance for all epochs)",
            "learning_rate": args.lr,
            "max_grad_norm": args.max_grad_norm,
            "smoke_only": bool(args.smoke_only),
        },
        "dataset": {
            "train_file": str(args.train_jsonl),
            "eval_file": str(args.eval_jsonl),
            "train_total": len(all_train_records),
            "eval_total": len(all_eval_records),
            "train_selected": len(train_examples),
            "eval_selected": len(eval_examples),
            "train_sha256": _file_sha256(Path(args.train_jsonl)),
            "eval_sha256": _file_sha256(Path(args.eval_jsonl)),
            "train_ids_unique": True,
            "eval_ids_unique": True,
            "train_eval_overlap": 0,
        },
        "lengths": lengths,
        "environment": env_info,
        "train_file": str(args.train_jsonl),
        "eval_file": str(args.eval_jsonl),
    }
    write_json(out_dir / "config.json", config)
    log(f"Environment: {json.dumps(env_info, ensure_ascii=False)}")
    log(f"Lengths: {json.dumps(lengths, ensure_ascii=False)}")

    metrics: dict[str, Any] = {
        "status": "loading",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "config": config,
        "dataset": config["dataset"],
        "train_ids": [ex["id"] for ex in train_examples],
        "eval_ids": [ex["id"] for ex in eval_examples],
        "epochs": [],
    }
    write_json(out_dir / "metrics.json", metrics)

    model = None
    try:
        compute_dtype = torch.bfloat16 if args.compute_dtype == "bfloat16" else torch.float16
        torch.cuda.reset_peak_memory_stats()
        load_started = time.time()
        log(f"Loading base model from {model_dir}...")
        base_model = _load_base_model(model_dir, compute_dtype)
        metrics["load_seconds"] = round(time.time() - load_started, 2)
        metrics["vram_after_load"] = _cuda_memory_mib(torch)
        log(f"Base model loaded in {metrics['load_seconds']} s; VRAM {metrics['vram_after_load']}")
        model = _attach_lora(
            base_model, args.trainable_layers, args.lora_r, args.lora_alpha, compute_dtype
        )
        metrics["embed_dtype"] = str(model.get_input_embeddings().weight.dtype)
        metrics["lm_head_dtype"] = str(model.get_output_embeddings().weight.dtype)
        metrics["vram_after_lora"] = _cuda_memory_mib(torch)
        metrics["vram_load"] = {
            "after_base_load": metrics["vram_after_load"],
            "after_lora": metrics["vram_after_lora"],
            "peak_during_load_mib": round(torch.cuda.max_memory_allocated() / 1048576, 1),
        }
        metrics["lora_trainable_params"] = sum(
            p.numel() for p in model.parameters() if p.requires_grad
        )
        metrics["lora_trainable_tensors"] = sum(
            1 for p in model.parameters() if p.requires_grad
        )
        metrics["lora_module_names"] = sorted(
            name
            for name, module in model.named_modules()
            if name.endswith((".lora_A.default", ".lora_A"))
        )
        log(
            f"LoRA attached: {metrics['lora_trainable_tensors']} tensors, "
            f"{metrics['lora_trainable_params']} trainable params"
        )
        # Пробный шаг: forward+backward с проверкой градиентов и VRAM, без обновления весов.
        metrics["status"] = "smoke_probe"
        write_json(out_dir / "metrics.json", metrics)
        _set_training_mode(model)
        probe_example = train_examples[0]
        probe_started = time.time()
        torch.cuda.reset_peak_memory_stats()
        probe_loss = _answer_loss(model, probe_example, torch)
        probe_loss_value = float(probe_loss.detach().float().cpu())
        if not math.isfinite(probe_loss_value):
            raise RuntimeError(f"Non-finite probe loss: {probe_loss_value}")
        probe_loss.backward()
        probe_grads = [
            (name, param.grad)
            for name, param in model.named_parameters()
            if param.requires_grad
        ]
        probe_present = sum(1 for _, grad in probe_grads if grad is not None)
        probe_norm = math.sqrt(
            sum(
                float(grad.detach().float().pow(2).sum().cpu())
                for _, grad in probe_grads
                if grad is not None
            )
        )
        probe_max_abs = max(
            (float(grad.detach().abs().max().cpu()) for _, grad in probe_grads if grad is not None),
            default=0.0,
        )
        probe_finite = all(
            bool(torch.isfinite(grad).all().item())
            for _, grad in probe_grads
            if grad is not None
        )
        smoke_check = {
            "step": 1,
            "probe": True,
            "optimizer_step_applied": False,
            "example_id": probe_example["id"],
            "loss": round(probe_loss_value, 6),
            "answer_tokens": probe_example["answer_tokens"],
            "sequence_tokens": len(probe_example["full_ids"]),
            "grad_tensors_total": len(probe_grads),
            "grad_tensors_present": probe_present,
            "grad_total_norm": round(probe_norm, 6),
            "grad_max_abs": round(probe_max_abs, 6),
            "grad_finite": probe_finite,
            "vram": _cuda_memory_mib(torch),
            "seconds": round(time.time() - probe_started, 3),
        }
        smoke_ok = (
            probe_present > 0
            and probe_present == len(probe_grads)
            and probe_norm > 0.0
            and math.isfinite(probe_norm)
            and probe_finite
        )
        smoke_check["passed"] = bool(smoke_ok)
        metrics["smoke_check"] = smoke_check
        write_json(out_dir / "smoke_check.json", smoke_check)
        write_json(out_dir / "metrics.json", metrics)
        log(f"Smoke probe: {json.dumps(smoke_check, ensure_ascii=False)}")
        model.zero_grad(set_to_none=True)
        del probe_loss
        gc.collect()
        torch.cuda.empty_cache()
        if not smoke_ok:
            metrics["status"] = "smoke_failed"
            write_json(out_dir / "metrics.json", metrics)
            return EXIT_SMOKE
        if args.smoke_only:
            metrics["status"] = "smoke_only_ok"
            metrics["total_seconds"] = round(time.time() - started, 2)
            write_json(out_dir / "metrics.json", metrics)
            log("Smoke-only probe passed; training skipped.")
            return 0

        metrics["status"] = "evaluating_before"
        write_json(out_dir / "metrics.json", metrics)

        eval_before_started = time.time()
        eval_before_loss = _evaluate_loss(model, eval_examples, torch)
        eval_before_gen = _evaluate_generation(
            model, tokenizer, eval_examples, args.max_new_tokens, torch
        )
        metrics["eval_before"] = {
            "loss": eval_before_loss,
            "generation": eval_before_gen,
            "seconds": round(time.time() - eval_before_started, 2),
        }
        metrics["vram_after_eval_before"] = _cuda_memory_mib(torch)
        log(
            f"Eval before: loss={eval_before_loss['loss']} "
            f"exact_match={eval_before_gen['exact_match']}/{eval_before_gen['examples']} "
            f"in {metrics['eval_before']['seconds']} s"
        )
        write_json(out_dir / "eval_before.json", metrics["eval_before"])
        _set_training_mode(model)

        trainable = [p for p in model.parameters() if p.requires_grad]
        optimizer = torch.optim.AdamW(trainable, lr=args.lr, weight_decay=0.0)
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.empty_cache()
        metrics["vram_before_train"] = _cuda_memory_mib(torch)
        metrics["status"] = "training"
        write_json(out_dir / "metrics.json", metrics)
        steps: list[dict[str, Any]] = []
        train_id_set = {ex["id"] for ex in train_examples}
        eval_id_set = {ex["id"] for ex in eval_examples}
        if train_id_set & eval_id_set:
            raise RuntimeError("Eval IDs must not appear in the training examples")
        total_steps = len(train_examples) * args.epochs
        training_peak_mib = 0.0
        train_started = time.time()
        for epoch_index in range(args.epochs):
            epoch_number = epoch_index + 1
            epoch_seed_value = epoch_seed(args.seed, epoch_index)
            order = build_epoch_order(len(train_examples), args.seed, epoch_index)
            if sorted(order) != list(range(len(train_examples))):
                raise RuntimeError(f"Epoch {epoch_number}: order is not a full permutation")
            epoch_ids = [train_examples[index]["id"] for index in order]
            if len(epoch_ids) != len(train_id_set) or set(epoch_ids) != train_id_set:
                raise RuntimeError(
                    f"Epoch {epoch_number}: train IDs are incomplete or duplicated"
                )
            if set(epoch_ids) & eval_id_set:
                raise RuntimeError(f"Epoch {epoch_number}: eval IDs found in training order")
            log(
                f"Epoch {epoch_number}/{args.epochs} shuffle_seed={epoch_seed_value} "
                f"order={json.dumps(epoch_ids, ensure_ascii=False)}"
            )
            torch.cuda.reset_peak_memory_stats()
            epoch_started = time.time()
            epoch_losses: list[float] = []
            epoch_token_loss_sum = 0.0
            epoch_answer_tokens = 0
            epoch_global_steps: list[int] = []
            for epoch_step, example_index in enumerate(order, start=1):
                example = train_examples[example_index]
                step_index = len(steps) + 1
                optimizer.zero_grad(set_to_none=True)
                step_started = time.time()
                loss = _answer_loss(model, example, torch)
                loss_value = float(loss.detach().float().cpu())
                if not math.isfinite(loss_value):
                    raise RuntimeError(f"Non-finite train loss at step {step_index}: {loss_value}")
                loss.backward()
                grad_stats = [
                    (name, param.grad)
                    for name, param in model.named_parameters()
                    if param.requires_grad
                ]
                grad_total_norm = math.sqrt(
                    sum(
                        float(grad.detach().float().pow(2).sum().cpu())
                        for _, grad in grad_stats
                        if grad is not None
                    )
                )
                clipped_norm = torch.nn.utils.clip_grad_norm_(trainable, args.max_grad_norm)
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)
                step_record = {
                    "step": step_index,
                    "epoch": epoch_number,
                    "epoch_step": epoch_step,
                    "example_id": example["id"],
                    "loss": round(loss_value, 6),
                    "grad_norm": round(grad_total_norm, 6),
                    "grad_norm_clipped": round(float(clipped_norm), 6),
                    "answer_tokens": example["answer_tokens"],
                    "sequence_tokens": len(example["full_ids"]),
                    "seconds": round(time.time() - step_started, 3),
                    "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 1048576, 1),
                    "vram": _cuda_memory_mib(torch),
                }
                steps.append(step_record)
                metrics["steps"] = steps
                write_json(out_dir / "metrics.json", metrics)
                log(
                    f"Epoch {epoch_number}/{args.epochs} step {step_index}/{total_steps} "
                    f"(epoch step {epoch_step}/{len(order)}) id={example['id']} "
                    f"loss={step_record['loss']} grad_norm={step_record['grad_norm']} "
                    f"peak_vram={step_record['peak_vram_mib']} MiB in {step_record['seconds']} s"
                )
                epoch_losses.append(loss_value)
                epoch_token_loss_sum += loss_value * example["answer_tokens"]
                epoch_answer_tokens += example["answer_tokens"]
                epoch_global_steps.append(step_index)
                del loss
                if args.smoke_only:
                    metrics["train_seconds"] = round(time.time() - train_started, 2)
                    metrics["status"] = "smoke_only_ok"
                    metrics["total_seconds"] = round(time.time() - started, 2)
                    write_json(out_dir / "metrics.json", metrics)
                    log("Smoke-only mode finished after 1 step; adapter was not saved.")
                    return 0
            epoch_peak_mib = round(torch.cuda.max_memory_allocated() / 1048576, 1)
            training_peak_mib = max(training_peak_mib, epoch_peak_mib)
            epoch_record = {
                "epoch": epoch_number,
                "epoch_index": epoch_index,
                "shuffle_seed": epoch_seed_value,
                "order": epoch_ids,
                "steps": len(order),
                "global_step_start": epoch_global_steps[0],
                "global_step_end": epoch_global_steps[-1],
                "mean_loss": round(sum(epoch_losses) / len(epoch_losses), 6),
                "token_weighted_mean_loss": round(
                    epoch_token_loss_sum / max(1, epoch_answer_tokens), 6
                ),
                "first_loss": round(epoch_losses[0], 6),
                "last_loss": round(epoch_losses[-1], 6),
                "min_loss": round(min(epoch_losses), 6),
                "max_loss": round(max(epoch_losses), 6),
                "answer_tokens": epoch_answer_tokens,
                "seconds": round(time.time() - epoch_started, 3),
                "peak_vram_mib": epoch_peak_mib,
            }
            metrics["epochs"].append(epoch_record)
            write_json(out_dir / "metrics.json", metrics)
            log(
                f"Epoch {epoch_number}/{args.epochs} finished: "
                f"mean_loss={epoch_record['mean_loss']} "
                f"token_weighted_mean_loss={epoch_record['token_weighted_mean_loss']} "
                f"steps={epoch_record['steps']} peak_vram={epoch_peak_mib} MiB "
                f"in {epoch_record['seconds']} s"
            )
        metrics["train_seconds"] = round(time.time() - train_started, 2)
        metrics["vram_after_train"] = _cuda_memory_mib(torch)
        metrics["vram_steps"] = {
            "before_train": metrics["vram_before_train"],
            "after_train": metrics["vram_after_train"],
            "peak_allocated_mib": round(training_peak_mib, 1),
            "optimizer_steps": len(steps),
            "epochs": len(metrics["epochs"]),
        }
        metrics["status"] = "evaluating_after"
        write_json(out_dir / "metrics.json", metrics)

        eval_after_started = time.time()
        eval_after_loss = _evaluate_loss(model, eval_examples, torch)
        eval_after_gen = _evaluate_generation(
            model, tokenizer, eval_examples, args.max_new_tokens, torch
        )
        metrics["eval_after"] = {
            "loss": eval_after_loss,
            "generation": eval_after_gen,
            "seconds": round(time.time() - eval_after_started, 2),
        }
        write_json(out_dir / "eval_after.json", metrics["eval_after"])
        log(
            f"Eval after: loss={eval_after_loss['loss']} "
            f"exact_match={eval_after_gen['exact_match']}/{eval_after_gen['examples']} "
            f"in {metrics['eval_after']['seconds']} s"
        )

        metrics["comparison"] = {
            "eval_loss_before": eval_before_loss["loss"],
            "eval_loss_after": eval_after_loss["loss"],
            "eval_loss_delta": round(eval_after_loss["loss"] - eval_before_loss["loss"], 6),
            "exact_match_before": eval_before_gen["exact_match"],
            "exact_match_after": eval_after_gen["exact_match"],
            "exact_match_delta": eval_after_gen["exact_match"] - eval_before_gen["exact_match"],
            "exact_match_rate_before": eval_before_gen["exact_match_rate"],
            "exact_match_rate_after": eval_after_gen["exact_match_rate"],
            "number_match_before": eval_before_gen["number_match"],
            "number_match_after": eval_after_gen["number_match"],
            "number_match_rate_before": eval_before_gen["number_match_rate"],
            "number_match_rate_after": eval_after_gen["number_match_rate"],
            "rule_id_match_before": eval_before_gen["rule_id_match"],
            "rule_id_match_after": eval_after_gen["rule_id_match"],
            "rule_id_match_rate_before": eval_before_gen["rule_id_match_rate"],
            "rule_id_match_rate_after": eval_after_gen["rule_id_match_rate"],
            "eval_examples": eval_after_gen["examples"],
            "epochs": args.epochs,
            "optimizer_steps": len(steps),
            "note": "Сравнение eval до/после; гиперпараметры не подбирались по eval. Это не оценка пригодности модели.",
        }

        adapter_dir = Path(args.adapter_dir) if args.adapter_dir else out_dir / "adapter"
        adapter_dir.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(str(adapter_dir))
        adapter_files = [
            {"name": p.name, "bytes": p.stat().st_size}
            for p in sorted(adapter_dir.iterdir())
            if p.is_file()
        ]
        if not any(item["name"] == "adapter_model.safetensors" for item in adapter_files):
            raise RuntimeError("adapter_model.safetensors was not saved")
        if any(item["name"] == "model.safetensors" for item in adapter_files):
            raise RuntimeError("Full model weights must not be written into adapter directory")
        metrics["adapter"] = {"dir": str(adapter_dir), "files": adapter_files}
        metrics["merged"] = False
        metrics["full_training"] = False
        metrics["status"] = "ok"
        metrics["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        metrics["total_seconds"] = round(time.time() - started, 2)
        write_json(out_dir / "metrics.json", metrics)
        log(f"Saved adapter to {adapter_dir}; files: {adapter_files}")
        return 0
    except Exception as exc:  # noqa: BLE001
        is_oom = _is_oom(exc)
        error_payload = {
            "error": f"{type(exc).__name__}: {exc}",
            "oom": is_oom,
            "stage": metrics.get("status"),
            "required_seq_len": required_seq_len,
            "trainable_layers": args.trainable_layers,
            "cpu_fallback": False,
        }
        write_json(out_dir / ("oom.json" if is_oom else "error.json"), error_payload)
        metrics["status"] = "oom" if is_oom else "error"
        metrics["error"] = error_payload
        write_json(out_dir / "metrics.json", metrics)
        log(f"{'OOM' if is_oom else 'ERROR'}: {error_payload['error']}")
        return EXIT_OOM if is_oom else 1
    finally:
        if model is not None:
            del model
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def _load_tokenizer(model_dir: Path) -> Any:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        str(model_dir),
        local_files_only=True,
        trust_remote_code=False,
        use_fast=True,
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer


def verify_adapter(args: argparse.Namespace) -> int:
    import torch
    from peft import PeftModel, get_peft_model_state_dict

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    if not torch.cuda.is_available():
        write_json(out_dir / "verify.json", {"loaded": False, "error": "CUDA is not available"})
        return EXIT_NO_GPU
    torch.manual_seed(args.seed)
    torch.cuda.manual_seed_all(args.seed)

    adapter_dir = Path(args.adapter_dir)
    adapter_config_path = adapter_dir / "adapter_config.json"
    adapter_weights_path = adapter_dir / "adapter_model.safetensors"
    if not adapter_config_path.is_file() or not adapter_weights_path.is_file():
        raise ValueError(f"Adapter files are missing in {adapter_dir}")
    if any((adapter_dir / name).exists() for name in ("model.safetensors", "model.safetensors.index.json")):
        raise ValueError("Adapter directory contains full model weights")
    adapter_config = json.loads(adapter_config_path.read_text(encoding="utf-8"))
    if int(adapter_config.get("r", -1)) != args.lora_r:
        raise ValueError(f"Unexpected adapter rank: {adapter_config.get('r')}")
    if adapter_config.get("peft_type") != "LORA":
        raise ValueError(f"Unexpected adapter type: {adapter_config.get('peft_type')}")

    model_dir = Path(args.model_dir)
    validate_model_dir(model_dir)
    tokenizer = _load_tokenizer(model_dir)
    eval_records = read_jsonl(Path(args.eval_jsonl))
    if args.verify_limit > 0:
        eval_records = eval_records[: args.verify_limit]
    eval_examples = _tokenize_examples(tokenizer, eval_records)
    required_seq_len = max(len(ex["full_ids"]) for ex in eval_examples)
    if required_seq_len > args.max_seq_len:
        write_json(out_dir / "verify.json", {"loaded": False, "error": "verify seq too long"})
        return EXIT_LENGTH

    compute_dtype = torch.bfloat16 if args.compute_dtype == "bfloat16" else torch.float16
    base = _load_base_model(model_dir, compute_dtype)
    model = PeftModel.from_pretrained(base, str(adapter_dir), is_trainable=False)
    model.eval()
    model.config.use_cache = True
    state = get_peft_model_state_dict(model)
    tensor_count = len(state)
    param_count = sum(int(t.numel()) for t in state.values())
    nonzero_tensors = sum(1 for t in state.values() if bool(t.float().abs().sum().item() > 0))
    if tensor_count == 0 or nonzero_tensors == 0:
        raise RuntimeError("Adapter weights are empty after loading")
    loss_result = _evaluate_loss(model, eval_examples, torch)
    generation = _evaluate_generation(
        model, tokenizer, eval_examples, args.max_new_tokens, torch
    )
    payload = {
        "loaded": True,
        "adapter_dir": str(adapter_dir),
        "adapter_config": {
            "peft_type": adapter_config.get("peft_type"),
            "r": adapter_config.get("r"),
            "lora_alpha": adapter_config.get("lora_alpha"),
            "target_modules": adapter_config.get("target_modules"),
            "base_model_name_or_path": adapter_config.get("base_model_name_or_path"),
        },
        "adapter_tensors_loaded": tensor_count,
        "adapter_params_loaded": param_count,
        "adapter_nonzero_tensors": nonzero_tensors,
        "eval_loss": loss_result,
        "generation": generation,
        "vram": _cuda_memory_mib(torch),
        "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 1048576, 1),
        "seconds": round(time.time() - started, 2),
    }
    write_json(out_dir / "verify.json", payload)
    log(
        f"Adapter loaded: tensors={tensor_count} params={param_count} "
        f"eval_loss={loss_result['loss']} exact_match={generation['exact_match']}/{generation['examples']}"
    )
    print(json.dumps({k: payload[k] for k in ("loaded", "adapter_tensors_loaded", "adapter_params_loaded", "seconds")}, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Локальное QLoRA smoke-обучение Qwen3-8B (вне TRIZ DSS)")
    parser.add_argument("--mode", choices=["train", "verify", "download"], default="train")
    parser.add_argument("--repo-id", default="unsloth/Qwen3-8B-bnb-4bit")
    parser.add_argument("--revision", default="1deaf68f694c40dbce295da300851729d759b21a")
    parser.add_argument("--model-dir", default="")
    parser.add_argument("--adapter-dir", default="")
    parser.add_argument("--train-jsonl", default="")
    parser.add_argument("--eval-jsonl", default="")
    parser.add_argument("--out-dir", default="")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epochs", type=_positive_int, default=1)
    parser.add_argument("--max-train", type=_positive_int, default=20)
    parser.add_argument("--trainable-layers", type=_positive_int, default=2)
    parser.add_argument("--lora-r", type=int, default=4)
    parser.add_argument("--lora-alpha", type=int, default=8)
    parser.add_argument("--max-seq-len", type=int, default=384)
    parser.add_argument("--max-new-tokens", type=int, default=64)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max-grad-norm", type=float, default=1.0)
    parser.add_argument("--eval-limit", type=_positive_int, default=20)
    parser.add_argument("--verify-limit", type=int, default=3)
    parser.add_argument("--compute-dtype", choices=["bfloat16", "float16"], default="bfloat16")
    parser.add_argument("--smoke-only", action="store_true")
    parser.add_argument("--offline", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.model_dir:
        raise SystemExit("--model-dir is required")
    try:
        if args.mode == "download":
            return download_model(args)
        if args.mode == "train":
            if not args.train_jsonl or not args.eval_jsonl or not args.out_dir:
                raise SystemExit("--train-jsonl, --eval-jsonl and --out-dir are required for train")
            return train(args)
        if args.mode == "verify":
            if not args.adapter_dir or not args.eval_jsonl or not args.out_dir:
                raise SystemExit("--adapter-dir, --eval-jsonl and --out-dir are required for verify")
            return verify_adapter(args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        log(f"FATAL: {type(exc).__name__}: {exc}")
        if args.out_dir:
            try:
                write_json(
                    Path(args.out_dir) / "fatal.json",
                    {"error": f"{type(exc).__name__}: {exc}"},
                )
            except OSError:
                pass
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
