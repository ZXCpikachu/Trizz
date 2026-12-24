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


def test_compact_workspace(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(900, 520)
    window.show()
    window.tabs.setCurrentIndex(3)
    qtbot.waitExposed(window)
    assert window.width() == 900 and window.height() == 520
    assert window.mode_combo.width() >= window.mode_combo.sizeHint().width()
    assert window.catalog_page.height() >= window.catalog_page.minimumSizeHint().height()


def test_workspace_shell_has_splitter_status_and_shortcuts(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.splitter.count() == 2
    assert window.width() <= window.screen().availableGeometry().width()
    assert window.height() <= window.screen().availableGeometry().height()
    assert window.tabs.tabText(0) == "Результаты"
    assert window.statusBar().currentMessage() == ""
    assert window.input.accessibleName() == "Текст задачи"
    shortcuts = {shortcut.key().toString() for shortcut in window.shortcuts}
    assert "Ctrl+Return" in shortcuts
    assert "Ctrl+Shift+Return" in shortcuts
    assert "Ctrl+N" not in shortcuts
    assert window.table.columnCount() == 7


def test_example_and_new_task_buttons_and_shortcuts_removed(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    buttons = {button.text() for button in window.findChildren(QPushButton)}
    assert "Подставить пример" not in buttons
    assert "Новая задача" not in buttons
    assert "Ctrl+N" not in {shortcut.key().toString() for shortcut in window.shortcuts}
    # Внутренний сброс сохранён и доступен без отдельной кнопки/сочетания.
    window.input.setPlainText("Необходимо увеличить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question is not None
    window.reset_task()
    assert not window.input.toPlainText()
    assert not window.output.toPlainText()
    assert window.current_question is None
    assert window.question_card.isHidden()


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


def test_clarification_round_shows_context_and_reasons(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.input.setPlainText("Нужна помощь с задачей")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question == "basic_domain"
    assert window.question_header.text() == "Раунд 1 · Вопросов: 3"
    assert window.round_keys == ["basic_domain", "basic_object", "basic_goal"]
    answer = window.custom_answers["basic_domain"]
    assert "сузить" in window.custom_form.labelForField(answer).toolTip()
    assert all(window.custom_form.isRowVisible(box) for box in window.custom_answers.values())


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


def test_finish_round_early_and_return(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.input.setPlainText("Повысить производительность сервера. Бюджет ограничен.")
    window.analyze_task()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    first = window.round_keys.copy()
    assert len(first) == 5
    window.answers["repeated_operations"].group.button(1).click()
    window.finish_questions.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert not window.round_keys and window.last_result is not None
    window.back_button.click()
    assert window.round_keys == first
    assert window.answers["repeated_operations"].currentData() is True


def test_server_round_skip_back_and_auto_finish(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.input.setPlainText("Повысить производительность сервера")
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.round_keys == list(window.answers)
    assert all(box.isVisible() for box in window.answers.values())
    window.answers["repeated_operations"].group.button(1).click()
    window.answers["variable_load"].group.button(2).click()
    assert window.answers["repeated_operations"].currentData() is True
    assert window.answers["variable_load"].currentData() is False
    assert window.answers["independent_operations"].currentData() is None
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.current_question is None
    assert "Кеширование" in window.output.toPlainText()
    assert "Расчёт рейтинга" not in window.output.toPlainText()
    window.details_button.click()
    assert "Расчёт рейтинга" in window.output.toPlainText()
    window.back_button.click()
    assert window.round_keys == list(window.answers)
    assert window.answers["variable_load"].currentData() is False
    window.input.setPlainText("Новая задача")
    assert not window.history and not window.question_card.isVisible()


def test_pipe_example_human_questions_and_compact_deterministic_candidates(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(1240, 960)
    window.show()
    window.input.setPlainText(
        "Как определить направление потока воды внутри трубы, не вскрывая её?"
    )
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert list(window.custom_answers) == [
        "eng_external_access", "eng_pipe_material", "eng_heat_allowed"
    ]
    assert window.current_question == "eng_external_access"
    assert window.round_keys == ["eng_external_access", "eng_pipe_material", "eng_heat_allowed"]
    analysis_text = window.output.toPlainText()
    assert "Объект: труба" in analysis_text and "Среда: вода" in analysis_text
    assert "определить направление потока" in analysis_text
    assert "Указатель физических эффектов" in analysis_text
    assert "Неизвестно: материал трубы" in analysis_text

    # Доступ снаружи — Да; материал — стальная; локальный нагрев — Да.
    access = window.custom_answers["eng_external_access"]
    access.group.button(1).click()
    material = window.custom_answers["eng_pipe_material"]
    material.mode.setCurrentIndex(material.mode.findData(True))
    material.entry.setText("стальная")
    heat = window.custom_answers["eng_heat_allowed"]
    heat.group.button(1).click()
    window.next_button.click()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)

    text = window.output.toPlainText()
    qtbot.waitUntil(lambda: window.output.height() > window.results_page.height() // 2)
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
    assert window.clarification_round == 1


def test_saved_no_ai_uses_full_results_height(qtbot, monkeypatch, tmp_path):
    from triz_dss.infrastructure import preferences
    from triz_dss.main import MODE_NO_AI

    monkeypatch.setattr(preferences, "preferences_path", lambda: tmp_path / "preferences.json")
    preferences.save_analysis_mode(MODE_NO_AI)
    window = MainWindow()
    qtbot.addWidget(window)
    window.resize(1240, 960)
    window.show()
    qtbot.waitExposed(window)
    assert window.mode_combo.currentData() == "no_ai"
    assert window.local_ai.progress_widget.isHidden()
    assert window.output.isVisible()
    assert window.output.height() >= window.local_ai.results_widget.viewport().height() - 12
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("ai"))
    assert window.output.isHidden()
    assert window.local_ai.progress_widget.isVisible()


def test_deterministic_questions_in_results_before_solutions_and_clean_restart(qtbot):
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    content = window.local_ai.results_widget.widget()
    assert content.isAncestorOf(window.question_card)
    assert content.isAncestorOf(window.local_ai.questions_widget)
    assert content.isAncestorOf(window.output)
    assert not window.left_panel.isAncestorOf(window.question_card)
    assert window.left_panel.isAncestorOf(window.fact_cards["domain"])
    layout = window.local_ai.results_content_layout
    card_index = layout.indexOf(window.question_card)
    ai_questions_index = layout.indexOf(window.local_ai.questions_widget)
    output_index = layout.indexOf(window.output)
    result_index = layout.indexOf(window.local_ai.result_box)
    assert {"card": card_index, "questions": ai_questions_index,
            "output": output_index, "result": result_index}
    assert card_index < output_index < result_index
    assert ai_questions_index < output_index

    window.sidebar_toggle.click()
    assert window.left_panel.isHidden()
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.tabs.setCurrentIndex(3)
    window.input.setPlainText(
        "Необходимо увеличить производительность сервера без увеличения энергопотребления."
    )
    window.analyze_task()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert window.tabs.currentIndex() == 0
    assert window.current_question is not None
    assert window.question_card.isVisible()
    assert window.local_ai.questions_widget.isHidden()

    # Накапливаем старые факты, ответы и оценки, затем меняем текст задачи.
    window.overrides["limits"].setText("старое ограничение")
    window.answers["repeated_operations"].setCurrentIndex(1)
    window.scores["cache"] = {"goal": 0.5}
    window.confirmations["cache"] = {"constraint": True}
    window.solution_measurements["cache"] = {}
    window.input.setPlainText(
        "Как определить направление потока воды внутри трубы, не вскрывая её?"
    )
    assert window.overrides["limits"].text() == ""
    assert window.answers["repeated_operations"].currentData() is None
    assert not window.scores and not window.confirmations and not window.solution_measurements
    assert window.current_question is None
    assert window.question_card.isHidden()

    # Ctrl+Return (тот же обработчик, что у главной кнопки) запускает анализ чисто.
    window.tabs.setCurrentIndex(3)
    shortcut = next(
        item for item in window.shortcuts
        if item.key().toString() == "Ctrl+Return"
    )
    shortcut.activated.emit()
    qtbot.waitUntil(
        lambda: not window.background.busy and window.current_question is not None,
        timeout=10000,
    )
    assert window.tabs.currentIndex() == 0
    assert window.current_question == "eng_external_access"
    assert list(window.custom_answers) == [
        "eng_external_access", "eng_pipe_material", "eng_heat_allowed"
    ]
    assert "basic_domain" not in window.custom_answers
    assert not window.server_keys
    assert not window.scores and not window.confirmations and not window.solution_measurements
    visible_rows = sum(
        1 for widget in window.custom_answers.values()
        if window.custom_form.isRowVisible(widget)
    )
    assert visible_rows == 3
    assert window.question_card.isVisible()


def test_knowledge_button_panels_align_grid_without_clipping(qtbot, tmp_path):
    from triz_dss.ui.knowledge_dialog import KnowledgeManagerDialog

    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.tabs.setCurrentIndex(3)
    window.resize(1024, 700)
    qtbot.wait(30)
    page = window.catalog_page
    buttons = list(window.catalog_buttons)
    assert len(buttons) == 8
    assert window.catalog_actions.horizontalSpacing() == 8
    assert window.catalog_actions.verticalSpacing() == 8
    heights = {button.height() for button in buttons}
    assert len(heights) == 1 and next(iter(heights)) >= 36
    for button in buttons:
        assert button.isVisible()
        geometry = button.geometry()
        assert geometry.right() <= page.width() - 8
        assert geometry.bottom() <= page.height()
        assert button.width() >= button.minimumSizeHint().width()
    # Вертикальные зазоры между строками одинаковы, горизонтальные — тоже.
    top = buttons[0].geometry().y()
    same_row = [b for b in buttons if b.geometry().y() == top]
    assert len(same_row) in {1, 2}
    if len(same_row) == 2:
        gap = same_row[1].geometry().x() - (
            same_row[0].geometry().x() + same_row[0].geometry().width()
        )
        assert gap == 8
    rows = sorted({b.geometry().y() for b in buttons})
    assert len(rows) >= 2
    if len(rows) > 1:
        row_buttons = [b for b in buttons if b.geometry().y() == rows[0]]
        gap_vertical = rows[1] - (rows[0] + row_buttons[0].height())
        assert gap_vertical == 8

    engine = create_database_engine(tmp_path / "knowledge_layout.sqlite")
    migrate(engine)
    dialog = KnowledgeManagerDialog(engine, window)
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.resize(520, 640)
    qtbot.wait(30)
    assert dialog.action_buttons
    assert dialog.actions_layout.horizontalSpacing() == 8
    assert dialog.actions_layout.verticalSpacing() == 8
    dialog_heights = {button.height() for button in dialog.action_buttons}
    assert len(dialog_heights) == 1 and next(iter(dialog_heights)) >= 36
    for button in dialog.action_buttons:
        assert button.isVisible()
        assert button.geometry().right() <= dialog.width() - 16
        assert button.width() >= button.minimumSizeHint().width()
    dialog.close()
    window.close()
    engine.dispose()


def test_pipe_direction_without_shutdown_exact_text_asks_heat_permission_no_ai(qtbot):
    task = (
        "Как определить направление потока воды внутри трубы, не вскрывая её "
        "и не останавливая подачу воды?"
    )
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    window.mode_combo.setCurrentIndex(window.mode_combo.findData("no_ai"))
    window.input.setPlainText(task)
    window.run_analysis()
    qtbot.waitUntil(lambda: not window.background.busy, timeout=10000)
    assert list(window.custom_answers) == [
        "eng_external_access", "eng_pipe_material", "eng_heat_allowed"
    ]
    prompts = [
        window.custom_form.labelForField(widget).text()
        for widget in window.custom_answers.values()
    ]
    assert "Допустимо ли локальное тепловое воздействие?" in prompts
    assert "допустимость локального теплового воздействия" in window.output.toPlainText()
    assert window.current_question == "eng_external_access"
    assert window.question_card.isVisible()
