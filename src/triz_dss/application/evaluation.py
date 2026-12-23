"""Офлайн-оценка детерминированного банка кандидатов на размеченном наборе.

Метрики считаются только по фактически имеющимся в наборе меткам; если
экспертной разметки нет, это черновая оценка, а не подтверждение качества.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from triz_dss.application.deterministic_solver import build_deterministic_analysis
from triz_dss.engine.text import analyze


def _ndcg_at_k(relevant_positions: Sequence[int], k: int, total_relevant: int) -> float:
    dcg = sum(
        1.0 / math.log2(rank + 1)
        for rank in relevant_positions
        if rank <= k
    )
    ideal = sum(1.0 / math.log2(rank + 1) for rank in range(1, min(k, total_relevant) + 1))
    return dcg / ideal if ideal > 0 else 0.0


def evaluate_task(
    task: Mapping[str, Any],
    cards: Sequence[Mapping[str, Any]],
    *,
    limit: int = 5,
) -> dict[str, Any]:
    task_id = str(task.get("id") or "")
    text = str(task.get("task") or "")
    constraints = [str(item) for item in task.get("constraints") or []]
    full_text = text + (". Ограничения: " + "; ".join(constraints) if constraints else "")
    analysis = build_deterministic_analysis(
        full_text,
        session=analyze(text),
        cards=cards,
        limit=limit,
    )
    candidate_ids = [item.id for item in analysis.candidates]
    top3 = candidate_ids[:3]
    top5 = candidate_ids[:5]
    allowed = {str(item) for item in task.get("allowed_method_ids") or []}
    forbidden = {str(item) for item in task.get("forbidden_method_ids") or []}
    expected_tools = {str(item) for item in task.get("expected_tools") or []}
    got_tools = {item.tool_id for item in analysis.task_model.tools}
    relevant_ranks = [
        index + 1 for index, item_id in enumerate(candidate_ids[:5]) if item_id in allowed
    ]
    hits3 = sum(1 for item_id in top3 if item_id in allowed)
    hits5 = sum(1 for item_id in top5 if item_id in allowed)
    first_relevant = next(
        (index + 1 for index, item_id in enumerate(candidate_ids) if item_id in allowed),
        None,
    )
    forbidden_hits = [item_id for item_id in top5 if item_id in forbidden]
    row = {
        "id": task_id,
        "domain": str(task.get("domain") or ""),
        "task_type": str(task.get("task_type") or ""),
        "candidates": candidate_ids,
        "allowed_method_ids": sorted(allowed),
        "forbidden_method_ids": sorted(forbidden),
        "hits_top3": hits3,
        "hits_top5": hits5,
        "precision_at_3": hits3 / min(3, len(top3)) if top3 else 0.0,
        "precision_at_5": hits5 / max(1, len(top5)),
        "recall_at_5": hits5 / len(allowed) if allowed else None,
        "mrr": 1.0 / first_relevant if first_relevant else 0.0,
        "ndcg_at_5": _ndcg_at_k(relevant_ranks, 5, len(allowed)) if allowed else None,
        "forbidden_top5": forbidden_hits,
        "expected_tools": sorted(expected_tools),
        "got_tools": sorted(got_tools),
        "tools_exact": bool(expected_tools) and expected_tools == got_tools,
        "tools_missing": sorted(expected_tools - got_tools),
        "tools_extra": sorted(got_tools - expected_tools),
        "unknowns": list(analysis.task_model.unknowns),
        "contradictions": [
            item.kind for item in analysis.task_model.contradictions
        ],
        "classifications": list(analysis.task_model.classifications),
        "reference_only_in_top5": any(
            item.status == "reference_only" for item in analysis.candidates[:5]
        ),
        "standard_in_top5": any(
            item.source_kind == "standard" for item in analysis.candidates[:5]
        ),
    }
    return row


def evaluate_tasks(
    tasks: Sequence[Mapping[str, Any]],
    cards: Sequence[Mapping[str, Any]],
    *,
    limit: int = 5,
) -> dict[str, Any]:
    rows = [evaluate_task(task, cards, limit=limit) for task in tasks]
    ranked_rows = [row for row in rows if row["allowed_method_ids"]]
    count = len(ranked_rows)

    def average(key: str) -> float:
        return (
            sum(float(row[key]) for row in ranked_rows if row[key] is not None) / count
            if count
            else 0.0
        )

    tool_rows = [row for row in rows if row["expected_tools"]]
    tool_exact = sum(1 for row in tool_rows if row["tools_exact"])
    expected_total = sum(len(set(row["expected_tools"])) for row in tool_rows)
    expected_hit = sum(
        len(set(row["expected_tools"]) & set(row["got_tools"])) for row in tool_rows
    )
    got_total = sum(len(set(row["got_tools"])) for row in tool_rows)
    got_hit = sum(
        len(set(row["expected_tools"]) & set(row["got_tools"])) for row in tool_rows
    )
    return {
        "tasks_total": len(rows),
        "tasks_with_allowed_methods": count,
        "tasks_with_expected_tools": len(tool_rows),
        "precision_at_3": round(average("precision_at_3"), 4),
        "precision_at_5": round(average("precision_at_5"), 4),
        "recall_at_5": round(average("recall_at_5"), 4),
        "mrr": round(average("mrr"), 4),
        "ndcg_at_5": round(average("ndcg_at_5"), 4),
        "forbidden_top5": sum(len(row["forbidden_top5"]) for row in rows),
        "tool_recall": round(expected_hit / expected_total, 4) if expected_total else None,
        "tool_precision": round(got_hit / got_total, 4) if got_total else None,
        "tool_exact_tasks": tool_exact,
        "reference_only_tasks": sum(1 for row in rows if row["reference_only_in_top5"]),
        "standard_tasks": sum(1 for row in rows if row["standard_in_top5"]),
        "rows": rows,
    }
