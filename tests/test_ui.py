from PySide6.QtWidgets import QPushButton
from sqlalchemy.orm import Session

from triz_dss.domain.models import Rule
from triz_dss.engine.workflow import Template, solve
from triz_dss.infrastructure.database import create_database_engine, migrate
from triz_dss.infrastructure.matrix_review import seed_classical_matrix
from triz_dss.infrastructure.seed import (
    seed_parameters,
    seed_principles,
    seed_verified_matrix_cells,
)
from triz_dss.main import MainWindow


def test_workspace_shell_has_splitter_status_and_shortcuts(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.splitter.count() == 2
    assert window.minimumWidth() >= 1024
    assert window.tabs.tabText(0) == "Результаты"
    assert window.statusBar().currentMessage() == ""
    assert window.input.accessibleName() == "Текст задачи"
    shortcuts = {shortcut.key().toString() for shortcut in window.shortcuts}
    assert "Ctrl+Return" in shortcuts
    assert "Ctrl+Shift+Return" in shortcuts
    assert window.table.columnCount() == 7


def test_example_button_substitutes_water_pipe_text_without_analysis(qtbot, monkeypatch):
    example_text = "Как определить направление потока воды внутри трубы, не вскрывая её?"
    run_calls: list[int] = []
    monkeypatch.setattr(MainWindow, "run_analysis", lambda self: run_calls.append(1))
    window = MainWindow()
    qtbot.addWidget(window)
    buttons = [
        button
        for button in window.findChildren(QPushButton)
        if button.text() == "Подставить пример"
    ]
    assert len(buttons) == 1
    example = buttons[0]
    assert example.toolTip() == (
        "Заменяет текст задачи примером про направление потока воды в трубе."
    )
    window.input.setPlainText("Другая задача")
    example.click()
    assert window.input.toPlainText() == example_text
    qtbot.wait(50)
    assert run_calls == []
    assert not window.background.busy
    assert not window.local_ai.backend.busy
    assert window.output.toPlainText() == ""
    assert window.local_ai.user_text.text() == "Текст задачи ещё не передан."


def test_fact_cards_show_assumption_confirmed_and_unknown(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText(
        "Необходимо увеличить производительность сервера без увеличения энергопотребления."
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.fact_cards["domain"].status.text() == "предположение"
    assert window.fact_cards["object"].status.text() == "предположение"
    assert window.fact_cards["goal"].status.text() == "предположение"
    assert window.fact_cards["resources"].isHidden()
    window.overrides["object"].setText("Сервер")
    assert window.fact_cards["object"].status.text() == "подтверждено"
    window.fact_cards["object"].cleared.emit()
    assert window.fact_cards["object"].status.text() == "не указано"
    assert "object" not in window._facts_for({"object": "сервер"})
    window.overrides["object"].setText("Сервер")
    assert window._facts_for({"object": "процессор"})["object"] == "Сервер"
    window.extra_facts_button.setChecked(True)
    assert not window.fact_cards["resources"].isHidden()


def test_clarification_wizard_shows_progress_and_reason(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Нужна помощь с задачей")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "basic_domain"
    assert window.question_header.text() == "Вопрос 1 из 3"
    assert window.question_category.text() == "Область"
    assert "сузить" in window.question_reason.text()
    answer = window.custom_answers["basic_domain"]
    answer.mode.setCurrentIndex(2)
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "basic_object"
    assert window.question_header.text() == "Вопрос 2 из 3"
    assert window.question_category.text() == "Объект"


def test_result_cards_offer_evaluate_and_measure_links(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    html = window.output.toHtml()
    assert "evaluate:cache" in html
    assert "measure:cache" in html


def test_threshold_reassesses_without_reanalysis(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    rule = Rule("R", {"all": [
        {"fact": "domain", "operator": "equals", "value": "информационные технологии"},
        {"fact": "confirmed", "operator": "equals", "value": True},
    ]}, {"matched_R": True})
    template = Template("T", "Проверить", 1, "R", "Проверить", "Риск",
                        domain="информационные технологии", required=("component",))
    result = solve({"domain": "информационные технологии", "confirmed": True},
                   rules=(rule,), templates=(template,))
    window.last_result = result
    window._render_results(result)
    assert window.table.item(0, 2).text() == "Прошёл"
    window.threshold_field.setValue(0.9)
    assert window.table.item(0, 2).text() == "Ниже порога"


def test_analysis_shows_provenance_and_physical_separation(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText(
        "Конструкция должна быть жёсткой при эксплуатации и гибкой при транспортировке. "
        "Доступные ресурсы: инженер и неделя времени."
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    text = window.output.toPlainText()
    assert "Происхождение:" in text
    assert "Ресурсы: инженер и неделя времени" in text
    assert "разделение: по условиям" in text


def test_fuzzy_threshold_change_invalidates_analysis(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Распознанные и уточнённые сведения" in window.output.toPlainText()
    window.fuzzy_threshold_field.setValue(0.9)
    assert window.notice.text() == "Запустите анализ или сформируйте решения."
    assert window.output.toPlainText() == ""


def test_analysis_window(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "сервер" in window.output.toPlainText()
    assert "потенциальное техническое" in window.output.toPlainText()


def test_server_question_has_category_and_reason(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "repeated_operations"
    assert window.question_category.text() == "Сервер"
    assert "сервер" in window.question_reason.text().casefold()


def test_conditional_recommendation_requires_answer(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Недостаточно" in window.output.toPlainText()
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()
    assert "условно применимо" in window.output.toPlainText()


def test_selected_matrix_cell_used(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_verified_matrix_cells(session)
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.improving.setCurrentIndex(1)
    window.worsening.setCurrentIndex(3)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Использована выбранная ячейка" in window.output.toPlainText()


def test_new_task_clears_previous_answers(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.improving.setCurrentIndex(1)
    window.worsening.setCurrentIndex(3)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    window.reset_task()
    assert not window.input.toPlainText()
    assert not window.output.toPlainText()
    assert window.answers["repeated_operations"].currentData() is None
    assert window.improving.currentData() is None
    assert window.worsening.currentData() is None


def test_manual_correction_changes_recommendations_and_missing_questions(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "«Ресурсы»" in window.output.toPlainText()
    window.overrides["resources"].setText("Память")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "«Ресурсы»" not in window.output.toPlainText()
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()
    window.overrides["object"].setText("насос")
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" not in window.output.toPlainText()


def test_manual_case_does_not_hide_recommendation(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.overrides["object"].setText("Сервер")
    window.overrides["goal"].setText("Повысить производительность")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()


def test_failed_solve_clears_stale_results(qtbot, monkeypatch):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.last_result is not None
    assert window.table.rowCount() == 40
    monkeypatch.setattr("triz_dss.main.solve",
                        lambda *_args, **_kwargs: (_ for _ in ()).throw(ValueError("bad")))
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Ошибка расчёта" in window.output.toPlainText()
    assert window.last_result is None
    assert window.table.rowCount() == 0
    assert not window.solution_choices
    assert not window.evaluate_button.isEnabled()


def test_zero_weights_clear_view_and_restore_from_saved_result(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    for field in window.weight_fields.values():
        field.setValue(0)
    assert "Все веса равны нулю" in window.output.toPlainText()
    assert window.table.rowCount() == 0
    assert not window.evaluate_button.isEnabled()
    window.reset_weights()
    assert "Кеширование" in window.output.toPlainText()
    assert window.table.rowCount() == 40
    assert window.evaluate_button.isEnabled()


def test_changing_task_clears_previous_answers(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.overrides["object"].setText("другой объект")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.improving.setCurrentIndex(1)
    window.output.setPlainText("устаревший результат")
    window.input.setPlainText("Другая задача на производительность сервера")
    assert not window.overrides["object"].text()
    assert window.answers["repeated_operations"].currentData() is None
    assert window.improving.currentData() is None
    assert not window.output.toPlainText()


def test_ambiguous_domain_is_shown_for_user_selection(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Улучшить работу сервера в клинике")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Возможные области:" in window.output.toPlainText()
    assert "медицина" in window.output.toPlainText()
    assert "информационные технологии" in window.output.toPlainText()
    window.overrides["domain"].setText("медицина")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Область: медицина" in window.output.toPlainText()
    assert "Возможные области:" not in window.output.toPlainText()


def test_server_optimization_requires_explicit_goal(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Не увеличивать производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" not in window.output.toPlainText()
    window.overrides["goal"].setText("повысить производительность")
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Кеширование" in window.output.toPlainText()


def test_matrix_status_distinguishes_empty_from_unknown(qtbot, tmp_path):
    engine = create_database_engine(tmp_path / "kb.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_classical_matrix(session)
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.improving.setCurrentIndex(window.improving.findData(1))
    window.worsening.setCurrentIndex(window.worsening.findData(4))
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Выбранная ячейка матрицы пуста" in window.output.toPlainText()
    window.improving.setCurrentIndex(window.improving.findData(26))
    window.worsening.setCurrentIndex(window.worsening.findData(28))
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "нет подтверждённых данных" in window.output.toPlainText()


def test_non_server_knowledge_scenarios_in_window(qtbot, tmp_path):
    from triz_dss.infrastructure.expert_knowledge import EXTRA, seed_expert_knowledge

    engine = create_database_engine(tmp_path / "scenarios.sqlite")
    migrate(engine)
    with Session(engine) as session:
        seed_principles(session)
        seed_parameters(session)
        seed_expert_knowledge(session)
        session.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    for rule_id, domain, obj, _, _, title, _, _ in EXTRA:
        window.reset_task()
        window.input.setPlainText(f"Требуется улучшить работу: {obj}")
        window.overrides["domain"].setText(domain)
        window.overrides["object"].setText(obj)
        window.run_analysis()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        key = f"custom_rule_{rule_id}"
        assert key in window.custom_answers
        window.run_solutions()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert title not in window.output.toPlainText()
        window.custom_answers[key].setCurrentIndex(2)
        window.run_solutions()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert title not in window.output.toPlainText()
        window.custom_answers[key].setCurrentIndex(1)
        window.run_solutions()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert title in window.output.toPlainText()


def test_domain_choice_updates_questions_and_clears_hidden_answers(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    answer = window.answers["repeated_operations"]
    assert not window.server_form.isRowVisible(answer)
    window.input.setPlainText("Улучшить работу сервера в клинике")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "basic_domain"
    assert "Совпадения (медицина): клиника" in window.output.toPlainText()
    assert not window.overrides["domain"].text()
    choice = window.domain_choice
    for name in ("информационные технологии", "медицина"):
        index = choice.findText(name)
        assert index >= 0
        choice.setCurrentIndex(index)
        choice.activated.emit(index)
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
        assert "basic_domain" not in window.custom_answers
        if name == "информационные технологии":
            assert window.server_form.isRowVisible(answer)
            answer.setCurrentIndex(1)
    assert not window.server_form.isRowVisible(answer)
    assert answer.currentData() is None
    window.input.setPlainText("Улучшить производительность сервера")
    assert choice.currentIndex() == -1
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Предположение: информационные технологии" in choice.lineEdit().placeholderText()
    assert not choice.currentText()
    window.reset_task()
    assert not window.server_form.isRowVisible(answer)
    assert "Предположение" not in choice.lineEdit().placeholderText()


def test_assessments_tab_tracks_current_task(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    assert not window.tabs.isTabEnabled(1)
    window.input.setPlainText("Повысить производительность сервера")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.tabs.isTabEnabled(1)
    assert window.table.rowCount() == 40
    assert window.table.item(9, 4).text() == "100.0%"
    assert window.table.item(9, 5).text() == "100.0%"
    assert window.table.item(9, 6).text() == "100.0%"
    window.tabs.setCurrentIndex(1)
    window.reset_task()
    assert window.tabs.currentIndex() == 0
    assert window.table.rowCount() == 0
    assert not window.tabs.isTabEnabled(1)


def test_cpu_cooling_confirmations_and_goal_change(qtbot, tmp_path):
    from triz_dss.infrastructure.domain_repository import seed_domains
    from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge

    engine = create_database_engine(tmp_path / "cooling.sqlite")
    migrate(engine)
    with Session(engine) as db:
        seed_principles(db)
        seed_domains(db)
        seed_expert_knowledge(db)
        db.commit()
    window = MainWindow(engine)
    qtbot.addWidget(window)
    window.input.setPlainText(
        "При высокой нагрузке процессор компьютера сильно нагревается. "
        "Увеличение скорости вращения вентиляторов снижает температуру, "
        "но приводит к повышению уровня шума. Необходимо улучшить охлаждение "
        "процессора без увеличения шума."
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert "Область: электроника" in window.output.toPlainText()
    assert "Объект: процессор" in window.output.toPlainText()
    assert "без увеличения шума" in window.output.toPlainText()
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert not window.last_result.recommendations
    assert "площадь радиатора" not in window.output.toPlainText()
    assert window.current_question == "custom_rule_CPU_AREA"
    assert "площадь радиатора" in window.custom_form.labelForField(window.custom_answers[window.current_question]).text()
    window.custom_answers["custom_rule_CPU_AREA"].setCurrentIndex(2)
    window.custom_answers["custom_rule_CPU_FLOW"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert [r.template.principle for r in window.last_result.recommendations] == [2]
    assert "не проверено" in window.output.toPlainText()
    window.custom_answers["custom_rule_CPU_AREA"].setCurrentIndex(1)
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert {r.template.principle for r in window.last_result.recommendations} == {2, 17}
    window.overrides["goal"].setText("повысить производительность")
    window.run_solutions()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert not window.custom_answers
    assert not window.last_result.recommendations


def test_server_one_at_a_time_skip_back_and_auto_finish(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.input.setPlainText("Повысить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    for i, (key, box) in enumerate(window.answers.items()):
        assert window.current_question == key
        assert [b for b in window.answers.values() if b.isVisible()] == [box]
        if i == 0:
            box.setCurrentIndex(1)
        window.next_button.click()
        qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question is None
    assert "Кеширование" in window.output.toPlainText()
    assert "Расчёт рейтинга" not in window.output.toPlainText()
    window.details_button.click()
    assert "Расчёт рейтинга" in window.output.toPlainText()
    window.back_button.click()
    assert window.current_question == "precomputation_possible"
    window.input.setPlainText("Новая задача")
    assert not window.history and not window.question_card.isVisible()


def test_pipe_example_human_questions_and_compact_deterministic_candidates(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText(
        "Как определить направление потока воды внутри трубы, не вскрывая её?"
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert list(window.custom_answers) == [
        "eng_external_access", "eng_pipe_material", "eng_heat_allowed"
    ]
    assert window.current_question == "eng_external_access"
    assert "Вопрос 1 из 3" in window.question_header.text()
    analysis_text = window.output.toPlainText()
    assert "Объект: труба" in analysis_text and "Среда: вода" in analysis_text
    assert "определить направление потока" in analysis_text
    assert "Указатель физических эффектов" in analysis_text
    assert "Неизвестно: материал трубы" in analysis_text

    # Доступ снаружи — Да; материал — стальная; локальный нагрев — Да.
    access = window.custom_answers["eng_external_access"]
    access.setCurrentIndex(access.findData(True))
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "eng_pipe_material"
    material = window.custom_answers["eng_pipe_material"]
    material.mode.setCurrentIndex(material.mode.findData(True))
    material.entry.setText("стальная")
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "eng_heat_allowed"
    heat = window.custom_answers["eng_heat_allowed"]
    heat.setCurrentIndex(heat.findData(True))
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)

    text = window.output.toPlainText()
    assert "Краткие инженерные решения" in text
    assert "Кандидаты из единого каталога знаний" in text
    assert "Решений по правилам" in text
    assert "Кандидатов в каталоге" in text
    assert "Кандидатов: 5" in window.statusBar().currentMessage()
    assert "Тепловая метка" in text
    assert "Направленное время прохождения ультразвука" in text
    assert "Условно применимо" in text
    assert "не заменяют проверку применимости" in text
    assert "Ответьте на вопрос слева" not in text
    assert window.current_question is None
    assert set(window.asked_clarification_parameters) == {
        "eng_external_access", "eng_pipe_material", "eng_heat_allowed"
    }
    assert window.clarification_round == 2
