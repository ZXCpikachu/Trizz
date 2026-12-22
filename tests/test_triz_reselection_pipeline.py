"""Тесты repeated selection в triz_pipeline: промпт, пул, fallback-условие, ошибки."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
for _path in (TOOLS, ROOT / "src", ROOT / ".deps"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import triz_catalog
import triz_pipeline


@pytest.fixture(scope="module")
def cards() -> list[dict[str, Any]]:
    return triz_catalog.build_cards()


def _analysis(queries: list[str]) -> dict[str, Any]:
    return {
        "facts": ["в трубе течёт вода"],
        "unknowns": ["материал трубы"],
        "goal": "определить направление потока",
        "search_queries": queries,
    }


def test_repeated_selection_prompt_distinguishes_answers_and_keeps_schema(
    cards: list[dict[str, Any]],
) -> None:
    cards_by_id = triz_catalog.cards_by_id(cards)
    analysis = _analysis(["направление потока воды в трубе"])
    issued = [cards_by_id["PH-001"], cards_by_id["PH-002"]]
    default_prompt = triz_pipeline.build_selection_prompt("задача", analysis, issued, 2)
    assert "ПОВТОРНЫЙ выбор" not in default_prompt
    prompt = triz_pipeline.build_selection_prompt(
        "задача\n\nУточнения пользователя:\n- PH-001 | Время пиков прогнозируемо?: Да",
        analysis,
        issued,
        2,
        answers_text="- PH-001 | Время пиков прогнозируемо?: Да",
        repeated=True,
    )
    assert "ПОВТОРНЫЙ выбор" in prompt
    assert "Время пиков прогнозируемо?: Да" in prompt
    assert "не задавай их повторно" in prompt
    assert "пустой selected запрещён" not in prompt
    assert "selected может быть []" in prompt
    assert "вопросов больше нет" in prompt
    assert "questions обязательно" in prompt
    assert "исходные проверенные карточки" in prompt
    assert "Допустимые ID: PH-001, PH-002" in prompt
    for fragment in (
        "закрытые вопросы об одном условии",
        "без отрицаний",
        "без альтернатив",
        "без открытых вопросов",
        "Пример корректного JSON",
        '"questions":["Условие выполнено?"]',
        "«Да» — пользователь подтвердил условие",
        "«Нет» — пользователь опроверг условие",
        "пропуск или пустой ответ — неизвестно",
        "только по известным величинам с единицами измерения",
        "итоговый рейтинг не выставляй",
    ):
        assert fragment in prompt
    with pytest.raises(triz_pipeline.ValidationError, match="непустой список"):
        triz_pipeline.validate_selection({"selected": []}, {"PH-001"}, 2)


def test_validate_selection_requires_short_closed_questions() -> None:
    allowed = {"PH-001"}
    good_questions = (
        "Труба заполнена жидкостью?",
        "Есть ли доступ к наружной поверхности?",
        "Допустим ли локальный нагрев?",
        "Среда известна?",
    )
    for question in good_questions:
        selection = triz_pipeline.validate_selection(
            {"selected": [{"id": "PH-001", "reason": "подходит", "questions": [question]}]},
            allowed,
            2,
        )
        assert selection["selected"][0]["questions"] == [question]

    bad_questions = (
        "Как определить материал трубы?",
        "Какие данные известны?",
        "Почему это работает?",
        "Опишите режим работы?",
        "Есть ли доступ или нагрев?",
        "Труба не заполнена водой?",
        "Труба стальная и заполнена водой?",
        "?",
        "Труба стальная",
        "Очень длинный вопрос " + "про условие " * 30 + "известен?",
    )
    for question in bad_questions:
        with pytest.raises(triz_pipeline.ValidationError) as exc_info:
            triz_pipeline.validate_selection(
                {"selected": [{"id": "PH-001", "reason": "подходит", "questions": [question]}]},
                allowed,
                2,
            )
        message = str(exc_info.value)
        assert "selected[0].questions[0]" in message
        assert "ожидался непустой список" not in message


def test_pipeline_open_question_gets_corrective_retry(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    queries = ["направление потока воды в трубе"]
    calls: list[tuple[str, int]] = []
    questions_by_attempt = {
        1: ["Как определить материал трубы?"],
        2: ["Труба стальная?"],
    }

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append((stage, attempt))
        if stage == "analysis":
            return json.dumps(_analysis(queries), ensure_ascii=False)
        if stage == "selection":
            return json.dumps(
                {
                    "selected": [
                        {
                            "id": "PH-001",
                            "reason": "подходит",
                            "questions": questions_by_attempt[attempt],
                        }
                    ]
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {
                "applications": [
                    {
                        "id": "PH-001",
                        "steps": ["шаг"],
                        "confirmed": [],
                        "hypotheses": ["условная идея"],
                        "data_gaps": ["материал"],
                    }
                ]
            }
            if stage == "application"
            else {
                "critiques": [
                    {
                        "id": "PH-001",
                        "verdict": "conditional",
                        "conditions_met": [],
                        "conditions_unclear": ["материал"],
                        "contraindications_triggered": [],
                        "critique": "нужна проверка",
                        "verification": ["проверить материал"],
                    }
                ]
            },
            ensure_ascii=False,
        )

    result = triz_pipeline.run_pipeline(
        "Как определить направление воды в трубе, не вскрывая её?",
        retrieval_mode="lexical",
        runner=fake_runner,
        cards=cards,
        runs_dir=tmp_path,
        run_id="run-open-retry",
        use_cache=False,
    )
    assert result["selection"]["selected"][0]["questions"] == ["Труба стальная?"]
    assert result["metrics"]["stages"]["selection"]["attempts"] == 2
    errors = result["metrics"]["stages"]["selection"]["validation_errors"]
    assert len(errors) == 1
    assert "открытый вопрос" in errors[0] and "закрытый" in errors[0]
    assert calls[:4] == [
        ("analysis", 1),
        ("selection", 1),
        ("selection", 2),
        ("application", 1),
    ]
    attempt2_prompt = (
        tmp_path / "run-open-retry" / "prompts" / "selection-attempt-2.txt"
    ).read_text(encoding="utf-8")
    assert "Предыдущий ответ не прошёл проверку" in attempt2_prompt
    assert "открытый вопрос" in attempt2_prompt
    assert "Труба стальная?" not in attempt2_prompt  # ответ модели не подставляется в промпт
    assert "Пример корректного JSON" in attempt2_prompt


def test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(
    cards: list[dict[str, Any]],
) -> None:
    cards_by_id = triz_catalog.cards_by_id(cards)
    prior_card = cards_by_id["PH-001"]
    new_cards = [cards_by_id["M-006"], cards_by_id["R-007"]]
    prior_public: dict[str, Any] = {
        "queries": ["old"],
        "mode": "lexical",
        "meta": {},
        "issued_ids": ["PH-001", "PH-002"],
        "top": [
            {
                "id": "PH-001",
                "rank": 1,
                "kind": prior_card["kind"],
                "name": prior_card["name"],
                "score": 0.9,
            },
            {
                "id": "PH-002",
                "rank": 2,
                "kind": cards_by_id["PH-002"]["kind"],
                "name": cards_by_id["PH-002"]["name"],
                "score": 0.5,
            },
        ],
        "per_query": {},
        "rrf_k": 60,
    }
    new_public: dict[str, Any] = {
        "queries": ["new"],
        "mode": "lexical",
        "meta": {"cache_hit": False},
        "issued_ids": ["M-006", "R-007"],
        "top": [
            {
                "id": "M-006",
                "rank": 1,
                "kind": cards_by_id["M-006"]["kind"],
                "name": cards_by_id["M-006"]["name"],
                "score": 0.7,
            },
            {
                "id": "R-007",
                "rank": 2,
                "kind": cards_by_id["R-007"]["kind"],
                "name": cards_by_id["R-007"]["name"],
                "score": 0.6,
            },
        ],
        "per_query": {},
        "rrf_k": 60,
    }

    pool, public = triz_pipeline.merge_repeated_retrieval_pool(
        new_cards,
        new_public,
        prior_cards=[prior_card],
        prior_retrieval_public=prior_public,
        max_cards=2,
    )
    assert [card["id"] for card in pool] == ["PH-001", "M-006"]
    assert public["issued_ids"] == ["PH-001", "M-006"]
    assert [entry["id"] for entry in public["top"]] == ["PH-001", "M-006"]
    by_id = {entry["id"]: entry for entry in public["top"]}
    assert by_id["PH-001"]["kind"] == prior_card["kind"]
    assert by_id["PH-001"]["name"] == prior_card["name"]
    assert by_id["PH-001"]["score"] == 0.9  # реальные метаданные прежнего поиска сохранены
    assert by_id["M-006"]["score"] == 0.7
    assert public["queries"] == ["new"] and public["meta"] == {"cache_hit": False}
    assert len(pool) <= 2

    # Лимит max_cards соблюдается, исходная карточка имеет приоритет.
    pool_one, public_one = triz_pipeline.merge_repeated_retrieval_pool(
        new_cards,
        new_public,
        prior_cards=[prior_card],
        prior_retrieval_public=prior_public,
        max_cards=1,
    )
    assert [card["id"] for card in pool_one] == ["PH-001"]
    assert public_one["issued_ids"] == ["PH-001"]
    assert [entry["id"] for entry in public_one["top"]] == ["PH-001"]

    # Дубль исходной карточки в новом поиске не создаёт повторного ID.
    dup_public = dict(new_public)
    dup_public["issued_ids"] = ["PH-001", "M-006"]
    dup_public["top"] = [
        {
            "id": "PH-001",
            "rank": 1,
            "kind": prior_card["kind"],
            "name": prior_card["name"],
            "score": 0.8,
        },
        new_public["top"][0],
    ]
    pool_dup, public_dup = triz_pipeline.merge_repeated_retrieval_pool(
        [prior_card, cards_by_id["M-006"]],
        dup_public,
        prior_cards=[prior_card],
        prior_retrieval_public=prior_public,
        max_cards=2,
    )
    assert [card["id"] for card in pool_dup] == ["PH-001", "M-006"]
    assert public_dup["issued_ids"] == ["PH-001", "M-006"]
    assert len(public_dup["top"]) == 2
    assert {entry["id"] for entry in public_dup["top"]} == {"PH-001", "M-006"}


def test_is_empty_selection_failure_is_strict() -> None:
    empty = "попытка 1: selected: ожидался непустой список"
    empty2 = "попытка 2: selected: ожидался непустой список"

    def make(
        stage: str,
        message: str,
        errors: list[str],
        attempts: int = 2,
    ) -> triz_pipeline.StageError:
        return triz_pipeline.StageError(
            stage, message, attempts=attempts, validation_errors=errors
        )

    assert triz_pipeline.is_empty_selection_failure(
        make("selection", "формат не прошёл проверку после 2 попыток", [empty, empty2])
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make(
            "selection",
            "формат не прошёл проверку после 2 попыток",
            [
                empty,
                "попытка 2: selected[0]: ID отсутствует среди выданных карточек",
            ],
        )
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make(
            "selection",
            "формат не прошёл проверку после 2 попыток",
            [
                empty,
                "попытка 2: запрещённые поля оценок: $[0].score; selected: ожидался непустой список",
            ],
        )
    )
    # Отсутствующее поле и неверный тип не считаются точным пустым ответом.
    assert not triz_pipeline.is_empty_selection_failure(
        make(
            "selection",
            "формат не прошёл проверку после 2 попыток",
            [
                "попытка 1: selected: поле отсутствует (ожидался массив)",
                empty2,
            ],
        )
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make(
            "selection",
            "формат не прошёл проверку после 2 попыток",
            [
                "попытка 1: selected: ожидался массив, получен строка",
                empty2,
            ],
        )
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make(
            "selection",
            "ошибка вызова LLM: HTTP 429",
            [empty],
        )
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make("application", "формат не прошёл проверку", [empty, empty2])
    )
    assert not triz_pipeline.is_empty_selection_failure(
        make("selection", "формат не прошёл проверку", ["попытка 1: нет JSON-объекта", empty2])
    )
    pipeline_error = triz_pipeline.StageError(
        "selection", "формат не прошёл проверку", attempts=2, validation_errors=[empty]
    )
    assert not triz_pipeline.is_empty_selection_failure(pipeline_error)


def test_fallback_prompts_require_recheck_with_answers(cards: list[dict[str, Any]]) -> None:
    cards_by_id = triz_catalog.cards_by_id(cards)
    card = cards_by_id["PH-001"]
    analysis = _analysis(["направление потока воды в трубе"])
    selection = {
        "selected": [
            {
                "id": "PH-001",
                "name": card["name"],
                "kind": card["kind"],
                "source": card["source"],
                "status": card["status"],
                "reason": "исходное обоснование",
                "questions": ["Время пиков прогнозируемо?"],
            }
        ]
    }
    task_with_answers = (
        "задача про сервер\n\nУточнения пользователя:\n"
        "- PH-001 | Время пиков прогнозируемо?: Да"
    )
    application = triz_pipeline.build_application_prompt(
        task_with_answers,
        analysis,
        [card],
        selection,
        selection_fallback=True,
    )
    critique = triz_pipeline.build_critique_prompt(
        task_with_answers,
        analysis,
        [card],
        selection,
        {"applications": []},
        selection_fallback=True,
    )
    for prompt in (application, critique):
        assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" in prompt
        assert "перепроверь применимость" in prompt.lower()
        assert "с учётом уже полученных ответов" in prompt
        assert "Время пиков прогнозируемо?: Да" in prompt
        assert "не считай предыдущий выбор подтверждённым" in prompt
    assert "not_applicable" in critique
    assert "ПРЕДВАРИТЕЛЬНЫЕ кандидаты" not in triz_pipeline.build_application_prompt(
        task_with_answers, analysis, [card], selection
    )


def test_run_selection_stage_repeated_empty_is_strict_validation_error(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    cards_by_id = triz_catalog.cards_by_id(cards)
    issued = [cards_by_id["PH-001"]]
    analysis = _analysis(["направление потока воды в трубе"])
    prompts: list[str] = []

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        assert stage == "selection"
        prompts.append(prompt)
        return json.dumps({"selected": []}, ensure_ascii=False)

    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_selection_stage(
            "задача\n\nУточнения пользователя:\nВремя пиков прогнозируемо?: Да",
            analysis,
            issued,
            cards_by_id,
            2,
            fake_runner,
            tmp_path,
            answers_text="Время пиков прогнозируемо?: Да",
            repeated=True,
        )
    error = exc_info.value
    assert error.stage == "selection" and error.attempts == 2
    assert triz_pipeline.is_empty_selection_failure(error)
    assert len(prompts) == 2
    assert all("ПОВТОРНЫЙ выбор" in prompt for prompt in prompts)
    assert all("Время пиков прогнозируемо?: Да" in prompt for prompt in prompts)
    assert all("пустой selected запрещён" not in prompt for prompt in prompts)
    assert "selected: ожидался непустой список" in str(error)


def test_pipeline_primary_empty_selection_is_clear_error(
    cards: list[dict[str, Any]], tmp_path: Path
) -> None:
    queries = ["направление потока воды в трубе"]
    calls: list[tuple[str, int]] = []

    def fake_runner(prompt: str, stage: str, attempt: int) -> str:
        calls.append((stage, attempt))
        if stage == "analysis":
            return json.dumps(_analysis(queries), ensure_ascii=False)
        if stage == "selection":
            return json.dumps({"selected": []}, ensure_ascii=False)
        raise AssertionError(f"неожиданная стадия: {stage}")

    with pytest.raises(triz_pipeline.StageError) as exc_info:
        triz_pipeline.run_pipeline(
            "Как определить направление воды в трубе, не вскрывая её?",
            retrieval_mode="lexical",
            runner=fake_runner,
            cards=cards,
            runs_dir=tmp_path,
            run_id="run-empty-selection",
            use_cache=False,
        )
    error = exc_info.value
    assert error.stage == "selection"
    assert error.attempts == 2
    assert "Не удалось получить решения" in str(error)
    assert "selected:" not in str(error)
    assert triz_pipeline.is_empty_selection_failure(error)
    assert calls == [("analysis", 1), ("selection", 1), ("selection", 2)]
    assert not (tmp_path / "run-empty-selection" / "report.md").exists()
    metrics = json.loads(
        (tmp_path / "run-empty-selection" / "metrics.json").read_text(encoding="utf-8")
    )
    assert "Не удалось получить решения" in metrics["error"]
    assert "selected:" not in metrics["error"]
