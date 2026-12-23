from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import triz_catalog
import triz_pipeline
import triz_search


class FakeEmbedder:
    """Детерминированный эмбеддер без numpy/onnxruntime для тестов."""

    KEYWORDS = (
        "ультразвук",
        "тепл",
        "труб",
        "вод",
        "направлен",
        "магнит",
        "лазер",
        "метод",
        "эффект",
    )

    def __init__(self, model_version: str = "fake-e5-v1") -> None:
        self.model_version = model_version
        self.passage_calls = 0
        self.query_calls = 0

    def _vector(self, text: str) -> list[float]:
        low = text.lower()
        return [float(low.count(word)) for word in self.KEYWORDS] + [0.1]

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        self.passage_calls += 1
        return [self._vector(text) for text in texts]

    def embed_queries(self, texts: list[str]) -> list[list[float]]:
        self.query_calls += 1
        return [self._vector(text) for text in texts]


@pytest.fixture(scope="module")
def cards() -> list[dict[str, Any]]:
    return triz_catalog.build_cards()


def _issued_ids(task: str, queries: list[str], cards: list[dict[str, Any]]) -> list[str]:
    retrieval = triz_search.search_queries(
        [task, *queries], cards, "lexical", limit=10
    )
    return [item["id"] for item in retrieval["results"]]


def test_supplement_composition_and_sources() -> None:
    supplement = triz_catalog.load_supplement()
    assert len(supplement["methods"]) == 8
    assert len(supplement["mechanisms"]) == 8
    methods = {item["id"]: item for item in supplement["methods"]}
    mechanisms = {item["id"]: item for item in supplement["mechanisms"]}
    assert sorted(methods) == [f"M-{index:03d}" for index in range(1, 9)]
    assert sorted(mechanisms) == [f"PH-{index:03d}" for index in range(1, 9)]
    method_names = " ".join(item["name"] for item in methods.values()).lower()
    for fragment in ("икр", "ресурс", "функциональн", "противоречи", "матриц", "вепольн", "тримминг", "системный оператор"):
        assert fragment in method_names
    assert "ультразвук" in mechanisms["PH-001"]["name"].lower()
    assert "тепловая метка" in mechanisms["PH-002"]["name"].lower()
    base = triz_catalog.load_base_knowledge()
    base_ids = {rule["id"] for rule in base["rules"]} | {card["id"] for card in base["effects"]}
    for item in [*methods.values(), *mechanisms.values()]:
        assert item["id"] not in base_ids
        assert item["name"] and item["purpose"]
        assert item["conditions"] and item["contraindications"]
        assert item["steps"] and item["check"]
        assert item["status"] in {"verified", "hypothesis"}
        assert item["sources"]
        for source in item["sources"]:
            assert source["title"]
            assert source["url"].startswith(("http://", "https://"))
    domains = {item["domain"] for item in mechanisms.values()}
    assert len(domains) == 8


def test_supplement_validation_rejects_bad_structure() -> None:
    raw = json.loads(triz_catalog.SUPPLEMENT_PATH.read_text(encoding="utf-8"))
    raw_missing = json.loads(json.dumps(raw))
    raw_missing["mechanisms"] = raw_missing["mechanisms"][:-1]
    with pytest.raises(triz_catalog.SupplementError, match="не менее 8"):
        triz_catalog.validate_supplement(raw_missing)
    raw_duplicate = json.loads(json.dumps(raw))
    raw_duplicate["methods"][1]["id"] = raw_duplicate["methods"][0]["id"]
    with pytest.raises(triz_catalog.SupplementError, match="повторный ID"):
        triz_catalog.validate_supplement(raw_duplicate)
    raw_url = json.loads(json.dumps(raw))
    raw_url["methods"][0]["sources"][0]["url"] = "ftp://example.invalid/source"
    with pytest.raises(triz_catalog.SupplementError, match="URL"):
        triz_catalog.validate_supplement(raw_url)


def test_catalog_audit_counts_and_markdown() -> None:
    audit = triz_catalog.audit_catalog()
    effects = audit["effects"]
    assert effects["count"] == 61
    assert effects["unique_ids"] == 61
    assert effects["duplicate_ids"] == []
    assert len(effects["missing_domain_ids"]) == 3
    assert effects["sources"]["invalid"] == []
    assert effects["cards_without_sources"] == []
    workbook = audit["workbook"]
    assert workbook["count"] == 200
    assert workbook["unique_ids"] == 200
    assert workbook["covered_principles"] == 40
    assert set(workbook["principle_distribution"].values()) == {5}
    assert workbook["duplicate_ids"] == []
    matrix = audit["matrix"]
    assert matrix["verified_nonempty"] == 1247
    assert matrix["empty_confirmed"] == 273
    assert matrix["unresolved"] == ["26,28"]
    assert matrix["total_coordinates"] == 1521
    assert matrix["missing_coordinates"] == []
    assert matrix["invalid_values"] == []
    assert audit["supplement"]["methods"] == 8
    assert audit["supplement"]["mechanisms"] == 8
    assert audit["supplement"]["id_collisions_with_base"] == []
    assert audit["packages"]["entries"] >= 1
    assert audit["packages"]["id_collisions_with_base"] == []
    assert audit["cards_total"] == (
        workbook["count"] + effects["count"] + audit["principles"]["count"]
        + audit["supplement"]["methods"] + audit["supplement"]["mechanisms"]
        + audit["packages"]["entries"]
    )
    assert audit["cards_total"] >= 335
    markdown = triz_catalog.render_audit_markdown(audit)
    assert "1247" in markdown and "273" in markdown and "(26, 28)" in markdown
    assert "PH-001" in markdown and "kundtsches-staubrohr" in markdown


def test_lexical_search_uses_only_catalog_ids(cards: list[dict[str, Any]]) -> None:
    cards_by_id = triz_catalog.cards_by_id(cards)
    result = triz_search.search_cards(
        "Как определить направление воды в трубе, не вскрывая её?",
        cards,
        "lexical",
        limit=10,
    )
    assert result["mode"] == "lexical"
    assert result["meta"]["used"] is False
    assert result["results"]
    scores = [item["score"] for item in result["results"]]
    assert scores == sorted(scores, reverse=True)
    for item in result["results"]:
        assert item["id"] in cards_by_id
        assert item["name"] == cards_by_id[item["id"]]["name"]
        assert item["lexical_rank"] == item["rank"]
        assert item["semantic_rank"] is None
        assert item["rrf_score"] is None
    ultrasound = triz_search.search_cards("ультразвук", cards, "lexical", limit=5)
    assert "PH-001" in [item["id"] for item in ultrasound["results"]]


def test_rrf_fuse_formula_and_order() -> None:
    fused = triz_search.rrf_fuse(
        {
            "lexical": [{"id": "a", "score": 1.0}, {"id": "b", "score": 0.5}],
            "semantic": [{"id": "b", "score": 0.9}, {"id": "c", "score": 0.8}],
        },
        k=60,
    )
    assert [item["id"] for item in fused] == ["b", "a", "c"]
    by_id = {item["id"]: item for item in fused}
    assert by_id["a"]["score"] == pytest.approx(round(1 / 61, 8))
    assert by_id["b"]["score"] == pytest.approx(round(1 / 62 + 1 / 61, 8))
    assert by_id["c"]["score"] == pytest.approx(round(1 / 62, 8))
    assert by_id["b"]["components"]["lexical"]["rank"] == 2
    assert by_id["b"]["components"]["semantic"]["rank"] == 1
    with pytest.raises(ValueError):
        triz_search.rrf_fuse({}, k=0)


def test_hybrid_search_fake_embedder_and_cache(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    embedder = FakeEmbedder()
    query = "направление воды в трубе ультразвук"
    first = triz_search.search_cards(
        query,
        cards,
        "hybrid",
        embedder=embedder,
        cache_dir=tmp_path,
        limit=15,
    )
    assert first["results"]
    assert first["meta"]["cache_hit"] is False
    assert embedder.passage_calls == 1
    for item in first["results"]:
        assert item["rrf_score"] is not None
        assert item["semantic_rank"] is not None
        assert item["type_rank"] >= 1
    type_ranks: dict[str, list[int]] = {}
    for item in first["results"]:
        type_ranks.setdefault(item["kind"], []).append(item["type_rank"])
    for ranks in type_ranks.values():
        assert ranks == list(range(1, len(ranks) + 1))
    assert any(item["lexical_rank"] is None for item in first["results"]) or any(
        item["lexical_rank"] is not None for item in first["results"]
    )

    second = triz_search.search_cards(
        query,
        cards,
        "hybrid",
        embedder=embedder,
        cache_dir=tmp_path,
        limit=15,
    )
    assert second["meta"]["cache_hit"] is True
    assert embedder.passage_calls == 1
    assert [item["id"] for item in second["results"]] == [
        item["id"] for item in first["results"]
    ]


def test_index_cache_invalidation_and_corruption(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    embedder = FakeEmbedder("fake-v1")
    first = triz_search.load_or_build_index(cards, embedder, cache_dir=tmp_path)
    assert first["cache_hit"] is False
    assert first["model_version"] == "fake-v1"
    cache_file = Path(first["cache_path"])
    assert cache_file.is_file()

    second = triz_search.load_or_build_index(cards, embedder, cache_dir=tmp_path)
    assert second["cache_hit"] is True
    assert embedder.passage_calls == 1

    cache_file.write_text("{broken json", encoding="utf-8")
    rebuilt = triz_search.load_or_build_index(cards, embedder, cache_dir=tmp_path)
    assert rebuilt["cache_hit"] is False
    assert embedder.passage_calls == 2

    other_model = FakeEmbedder("fake-v2")
    changed = triz_search.load_or_build_index(cards, other_model, cache_dir=tmp_path)
    assert changed["cache_hit"] is False
    assert changed["content_hash"] != first["content_hash"]
    assert other_model.passage_calls == 1

    no_cache = triz_search.load_or_build_index(
        cards, other_model, cache_dir=tmp_path, use_cache=False
    )
    assert no_cache["cache_hit"] is False
    assert no_cache["cache_path"] is None
    assert other_model.passage_calls == 2


def test_search_queries_fuses_paraphrases(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    embedder = FakeEmbedder()
    result = triz_search.search_queries(
        ["направление воды в трубе", "ультразвуковой расходомер", "направление воды в трубе"],
        cards,
        "hybrid",
        embedder=embedder,
        cache_dir=tmp_path,
        limit=10,
    )
    assert result["queries"] == ["направление воды в трубе", "ультразвуковой расходомер"]
    assert result["results"]
    assert set(result["per_query"]) == set(result["queries"])
    for item in result["results"]:
        assert item["query_ranks"]
        assert item["best_query"] in result["queries"]
        assert item["rrf_score"] is not None
    with pytest.raises(triz_search.SearchError):
        triz_search.search_queries([], cards, "lexical")


def test_embedding_text_prefixes_and_missing_model(tmp_path: Path) -> None:
    assert triz_search.QUERY_PREFIX == "query: "
    assert triz_search.PASSAGE_PREFIX == "passage: "
    card = triz_catalog.cards_by_id(triz_catalog.build_cards())["PH-001"]
    text = triz_search.card_embedding_text(card)
    assert text.startswith("механизм:")
    assert "ультразвук" in text.lower()
    with pytest.raises(triz_search.SearchError, match="Не найдены файлы модели"):
        triz_search.verify_model_files(tmp_path)


def test_extract_json_object_variants() -> None:
    assert triz_pipeline.extract_json_object('{"a": 1}') == {"a": 1}
    assert triz_pipeline.extract_json_object('```json\n{"a": {"b": [1, 2]}}\n```') == {
        "a": {"b": [1, 2]}
    }
    assert triz_pipeline.extract_json_object('Вот ответ: {"ok": true} — конец') == {"ok": True}
    assert triz_pipeline.extract_json_object('{"a": 1,}') == {"a": 1}
    assert triz_pipeline.extract_json_object('{"a": "строка\nпродолжение"}') == {
        "a": "строка\nпродолжение"
    }
    assert triz_pipeline.extract_json_object(json.dumps('{"a": {"b": 2}}')) == {
        "a": {"b": 2}
    }
    with pytest.raises(triz_pipeline.ValidationError, match="длина ответа"):
        triz_pipeline.extract_json_object("без json")
    with pytest.raises(triz_pipeline.ValidationError):
        triz_pipeline.extract_json_object("")


def test_validators_ids_and_forbidden_scores() -> None:
    analysis = triz_pipeline.validate_analysis(
        {
            "facts": ["в трубе вода"],
            "unknowns": ["материал трубы"],
            "goal": "определить направление",
            "search_queries": ["направление воды в трубе", "направление воды в трубе"],
        }
    )
    assert analysis["search_queries"] == ["направление воды в трубе"]
    with pytest.raises(triz_pipeline.ValidationError, match="запрещённые поля оценок"):
        triz_pipeline.validate_analysis(
            {
                "facts": ["факт"],
                "unknowns": [],
                "goal": "цель",
                "search_queries": ["запрос"],
                "score": 99,
            }
        )
    with pytest.raises(triz_pipeline.ValidationError, match="отсутствует среди выданных"):
        triz_pipeline.validate_selection(
            {"selected": [{"id": "R-999", "reason": "x", "questions": ["?"]}]},
            {"R-001"},
            4,
        )
    selection = triz_pipeline.validate_selection(
        {
            "selected": [
                {"id": "R-001", "reason": "подходит", "questions": ["Среда известна?"]}
            ]
        },
        {"R-001"},
        4,
    )
    assert selection["selected"][0]["id"] == "R-001"
    with pytest.raises(triz_pipeline.ValidationError, match="нет применения"):
        triz_pipeline.validate_applications(
            {"applications": []}, ["R-001"]
        )
    applications = triz_pipeline.validate_applications(
        {
            "applications": [
                {
                    "id": "R-001",
                    "steps": ["шаг"],
                    "confirmed": ["факт"],
                    "hypotheses": ["условная идея"],
                    "data_gaps": ["нет данных"],
                }
            ]
        },
        ["R-001"],
    )
    assert applications["applications"][0]["hypotheses"] == ["условная идея"]
    with pytest.raises(triz_pipeline.ValidationError, match="verdict"):
        triz_pipeline.validate_critiques(
            {
                "critiques": [
                    {
                        "id": "R-001",
                        "verdict": "excellent",
                        "conditions_met": [],
                        "conditions_unclear": [],
                        "contraindications_triggered": [],
                        "critique": "x",
                        "verification": ["проверка"],
                    }
                ]
            },
            ["R-001"],
        )


def test_pipeline_success_fake_runner_and_answers(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    task = "Как определить направление воды в трубе, не вскрывая её?"
    queries = ["направление воды в трубе"]
    issued = _issued_ids(task, queries, cards)
    assert len(issued) >= 2
    id1, id2 = issued[0], issued[1]
    cards_by_id = triz_catalog.cards_by_id(cards)

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        if stage == "analysis":
            return json.dumps(
                {
                    "facts": ["в трубе течёт вода", "трубу нельзя вскрывать"],
                    "unknowns": ["материал и диаметр трубы"],
                    "goal": "определить направление потока без вскрытия",
                    "search_queries": queries,
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": id1,
                            "name": "Выдуманное моделью имя",
                            "reason": "карточка про направление потока",
                            "questions": ["Труба стальная?"],
                        },
                        {
                            "id": id2,
                            "reason": "дополнительный вариант",
                            "questions": ["есть ли доступ к поверхности?"],
                        },
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": card_id,
                            "steps": ["шаг применения"],
                            "confirmed": ["труба не вскрывается"],
                            "hypotheses": ["условная идея при доступе снаружи"],
                            "data_gaps": ["материал трубы"],
                        }
                        for card_id in (id1, id2)
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "critique":
            return json.dumps(
                {
                    "critiques": [
                        {
                            "id": card_id,
                            "verdict": "conditional",
                            "conditions_met": [],
                            "conditions_unclear": ["материал трубы"],
                            "contraindications_triggered": [],
                            "critique": "нужны данные о трубе",
                            "verification": ["проверить материал и доступ"],
                        }
                        for card_id in (id1, id2)
                    ]
                },
                ensure_ascii=False,
            )
        raise AssertionError(f"unexpected stage: {stage}")

    result = triz_pipeline.run_pipeline(
        task,
        answers_text="Труба стальная, доступ снаружи есть.",
        retrieval_mode="lexical",
        runner=fake_runner,
        cards=cards,
        runs_dir=tmp_path,
        run_id="run-ok",
        use_cache=False,
    )
    run_dir = result["run_dir"]
    assert run_dir == tmp_path / "run-ok"
    for name in (
        "task.txt",
        "answers.txt",
        "report.md",
        "metrics.json",
        "stage-1-analysis.json",
        "stage-2-retrieval.json",
        "stage-3-selection.json",
        "stage-4-application.json",
        "stage-5-critique.json",
    ):
        assert (run_dir / name).is_file(), name
    assert "Уточнения пользователя" in (run_dir / "task.txt").read_text(encoding="utf-8")
    assert "Труба стальная" in (run_dir / "prompts" / "analysis-attempt-1.txt").read_text(
        encoding="utf-8"
    )
    report = (run_dir / "report.md").read_text(encoding="utf-8")
    assert "## 1. Разбор задачи" in report
    assert "## 5. Критика и проверка условий" in report
    assert id1 in report and id2 in report
    assert "Гипотезы (не подтверждено, требует проверки)" in report
    assert "Выдуманное моделью имя" not in report
    selection = json.loads((run_dir / "stage-3-selection.json").read_text(encoding="utf-8"))
    assert selection["selected"][0]["name"] == cards_by_id[id1]["name"]
    assert selection["selected"][0]["kind"] == cards_by_id[id1]["kind"]
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["error"] is None
    assert metrics["selected_ids"] == [id1, id2]
    assert metrics["stages"]["analysis"]["attempts"] == 1
    assert metrics["verdicts"] == {id1: "conditional", id2: "conditional"}
    assert result["critiques"]["critiques"][0]["name"] == cards_by_id[id1]["name"]


def test_pipeline_retries_format_and_unknown_id_once(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    task = "Как определить направление воды в трубе, не вскрывая её?"
    queries = ["направление воды в трубе"]
    issued = _issued_ids(task, queries, cards)
    good_id = issued[0]
    calls: list[tuple[str, int]] = []

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append((stage, attempt))
        if stage == "analysis":
            if attempt == 1:
                return "это не JSON"
            return json.dumps(
                {
                    "facts": ["в трубе вода"],
                    "unknowns": [],
                    "goal": "определить направление",
                    "search_queries": queries,
                },
                ensure_ascii=False,
            )
        if stage == "selection":
            if attempt == 1:
                return json.dumps(
                    {
                        "selected": [
                            {"id": "R-999", "reason": "x", "questions": ["Труба стальная?"]}
                        ]
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "selected": [
                        {"id": good_id, "reason": "подходит", "questions": ["Труба стальная?"]}
                    ]
                },
                ensure_ascii=False,
            )
        if stage == "application":
            return json.dumps(
                {
                    "applications": [
                        {
                            "id": good_id,
                            "steps": ["шаг"],
                            "confirmed": [],
                            "hypotheses": ["условная идея"],
                            "data_gaps": ["нет данных"],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "critiques": [
                    {
                        "id": good_id,
                        "verdict": "conditional",
                        "conditions_met": [],
                        "conditions_unclear": ["данные"],
                        "contraindications_triggered": [],
                        "critique": "нужна проверка",
                        "verification": ["проверка"],
                    }
                ]
            },
            ensure_ascii=False,
        )

    result = triz_pipeline.run_pipeline(
        task,
        retrieval_mode="lexical",
        runner=fake_runner,
        cards=cards,
        runs_dir=tmp_path,
        run_id="run-retry",
    )
    metrics = result["metrics"]
    assert metrics["stages"]["analysis"]["attempts"] == 2
    assert metrics["stages"]["selection"]["attempts"] == 2
    assert len(metrics["stages"]["selection"]["validation_errors"]) == 1
    error_text = metrics["stages"]["selection"]["validation_errors"][0]
    assert "ID отсутствует среди выданных карточек" in error_text
    assert "R-999" not in error_text
    assert calls == [
        ("analysis", 1),
        ("analysis", 2),
        ("selection", 1),
        ("selection", 2),
        ("application", 1),
        ("critique", 1),
    ]
    assert result["selection"]["selected"][0]["id"] == good_id


def test_pipeline_explicit_error_after_failed_retry(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    task = "Как определить направление воды в трубе, не вскрывая её?"
    queries = ["направление воды в трубе"]
    calls: list[str] = []

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append(stage)
        if stage == "analysis":
            return json.dumps(
                {
                    "facts": ["в трубе вода"],
                    "unknowns": [],
                    "goal": "цель",
                    "search_queries": queries,
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {"selected": [{"id": "R-999", "reason": "x", "questions": ["?"]}]},
            ensure_ascii=False,
        )

    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_pipeline(
            task,
            retrieval_mode="lexical",
            runner=fake_runner,
            cards=cards,
            runs_dir=tmp_path,
            run_id="run-fail",
        )
    assert exc_info.value.stage == "selection"
    assert exc_info.value.attempts == 2
    assert any(
        "ID отсутствует среди выданных карточек" in error
        for error in exc_info.value.validation_errors
    )
    assert all("R-999" not in error for error in exc_info.value.validation_errors)
    assert calls == ["analysis", "selection", "selection"]
    metrics = json.loads((tmp_path / "run-fail" / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["error"] and "ID отсутствует среди выданных карточек" in metrics["error"]
    assert "R-999" not in metrics["error"]
    assert not (tmp_path / "run-fail" / "report.md").exists()


def test_pipeline_llm_error_is_explicit_and_not_retried(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    calls = 0

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        nonlocal calls
        calls += 1
        raise triz_pipeline.LLMError("тайм-аут llama-cli")

    with pytest.raises(triz_pipeline.StageError, match="ошибка вызова LLM"):
        triz_pipeline.run_pipeline(
            "тестовая задача",
            retrieval_mode="lexical",
            runner=fake_runner,
            cards=cards,
            runs_dir=tmp_path,
            run_id="run-timeout",
        )
    assert calls == 1
    metrics = json.loads((tmp_path / "run-timeout" / "metrics.json").read_text(encoding="utf-8"))
    assert "тайм-аут" in metrics["error"]


def test_run_process_success_timeout_and_nonzero(tmp_path: Path) -> None:
    ok = triz_pipeline.run_process(
        [sys.executable, "-c", "print('ok')"], cwd=tmp_path, timeout=20
    )
    assert ok["returncode"] == 0
    assert "ok" in ok["stdout"]
    with pytest.raises(triz_pipeline.LLMError, match="тайм-аут"):
        triz_pipeline.run_process(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            cwd=tmp_path,
            timeout=0.5,
        )
    with pytest.raises(triz_pipeline.LLMError, match="кодом 3"):
        triz_pipeline.run_process(
            [
                sys.executable,
                "-c",
                "import sys; print('bad', file=sys.stderr); sys.exit(3)",
            ],
            cwd=tmp_path,
            timeout=20,
        )


def test_llama_runner_command_without_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    llama = tmp_path / "llama-cli.exe"
    model = tmp_path / "model.gguf"
    llama.write_bytes(b"fake")
    model.write_bytes(b"fake")
    captured: dict[str, Any] = {}

    def fake_run_process(command: list[str], *, cwd: Path, timeout: float, env: dict[str, str]) -> dict[str, Any]:
        captured["command"] = command
        captured["cwd"] = cwd
        captured["timeout"] = timeout
        captured["env"] = env
        transcript = Path(command[command.index("-o") + 1])
        transcript.write_text('User: привет\nAssistant:\n{"ok": true}\n', encoding="utf-8")
        return {"returncode": 0, "stdout": "", "stderr": "", "elapsed_seconds": 0.01}

    monkeypatch.setattr(triz_pipeline, "run_process", fake_run_process)
    runner = triz_pipeline.LlamaCliRunner(
        llama_cli=llama,
        model_path=model,
        context_size=8192,
        threads=4,
        seed=42,
        timeout=123,
        work_root=tmp_path / "work",
    )
    answer = runner(prompt="промпт /no_think", stage="analysis", attempt=1)
    assert answer == '{"ok": true}'
    command = captured["command"]
    assert command[0] == str(llama)
    for flag in ("-st", "--jinja", "-ngl", "99", "-c", "8192", "--seed", "42"):
        assert flag in command
    assert command[command.index("-ngl") + 1] == "99"
    assert command[command.index("-n") + 1] == "700"
    assert "--lora" not in command
    assert "--model" not in command
    assert captured["timeout"] == 123
    assert captured["env"]["TEMP"].startswith(str(tmp_path / "work"))
    assert captured["env"]["CUDA_CACHE_DISABLE"] == "1"
    assert captured["env"]["PYTHONNOUSERSITE"] == "1"
    assert runner.calls and runner.calls[0]["stage"] == "analysis"
    assert (tmp_path / "work" / "llm" / "analysis" / "attempt-1" / "command.json").is_file()


def test_cli_missing_answers_file_returns_error(tmp_path: Path) -> None:
    code = triz_pipeline.main(
        [
            "--task",
            "тестовая задача",
            "--answers-file",
            str(tmp_path / "missing.txt"),
        ]
    )
    assert code == 2
