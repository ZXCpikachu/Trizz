# Graph Report - triz  (2026-12-19)

## Corpus Check
- 118 files · ~190,352 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 1185 nodes · 3298 edges · 81 communities (57 shown, 24 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 565 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `25817af7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- seed_parameters
- seed_expert_knowledge
- Principle
- MainWindow
- main.py
- xlsx_dictionary.py
- xlsx_dictionary.py
- domain/models.py
- Domain
- analyze
- rank
- infrastructure/__init__.py
- triz-dss
- Background
- evaluate
- solve
- text.py
- matrix_review.py
- test_synthesis.py
- 0007_server_goal.py
- pytest
- Техническое задание на разработку TRIZ DSS
- main.py
- sqlalchemy
- main
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- rule_editor.py
- MainWindow
- EvaluationDialog
- Инструкции для работы над TRIZ DSS
- Оценка решений по § 14–16
- Происхождение данных матрицы
- 19. Пользовательский интерфейс
- 23. Тестирование
- Уточняющие вопросы (§ 9)
- 6. Модуль анализа естественного языка
- 8. Модуль выявления противоречий
- Формирование решений по § 13
- Импорт словаря Excel
- 10. База знаний ТРИЗ
- GRAPHIFY.md
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1. Общие сведения
- 3. Архитектура приложения
- ._process
- .enter_solution_measurement
- RuleDialog
- xlsx_dictionary.py
- TypedAnswer
- seed_principles
- test_effects.py
- SelectionTests
- infrastructure/models.py
- extract_quantities
- Альтернативные решения для 200 сценариев
- database.py
- DictionaryButton
- xlsx_scenarios.py
- FactCard
- ._invalidate_display
- seed_domains
- TemplateDialog
- test_xlsx_dictionary.py
- PrincipleDialog
- create_database_engine
- 0007_server_goal.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 119 edges
2. `analyze()` - 71 edges
3. `solve()` - 71 edges
4. `create_database_engine()` - 70 edges
5. `migrate()` - 68 edges
6. `Журнал работ` - 60 edges
7. `seed_principles()` - 48 edges
8. `SolutionTemplate` - 31 edges
9. `seed_expert_knowledge()` - 31 edges
10. `ProductionRule` - 29 edges

## Surprising Connections (you probably didn't know these)
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `test_physical_contradiction_is_shown_in_window()` --uses--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `AnalysisSession`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py

## Import Cycles
- None detected.

## Communities (81 total, 24 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.14
Nodes (10): _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed() (+2 more)

### Community 1 - "seed_parameters"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "seed_expert_knowledge"
Cohesion: 0.16
Nodes (16): load_expert_knowledge(), seed_expert_knowledge(), ProductionRule, SolutionTemplate, delete_template(), list_templates(), update_template(), test_draft_scores_are_fallbacks_for_unchanged_templates() (+8 more)

### Community 3 - "Principle"
Cohesion: 0.18
Nodes (20): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), seed_classical_matrix(), KnowledgeSource, MatrixCell, Parameter (+12 more)

### Community 4 - "MainWindow"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "main.py"
Cohesion: 0.15
Nodes (13): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+5 more)

### Community 6 - "xlsx_dictionary.py"
Cohesion: 0.24
Nodes (7): LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary(), test_preview_is_read_only_and_import_idempotent()

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.13
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "domain/models.py"
Cohesion: 0.15
Nodes (18): ConstraintStatus, _limit(), verified_checks(), check_constraints(), ConstraintCheck, Requirement, risk_conflicts(), compatible_pairs() (+10 more)

### Community 9 - "Domain"
Cohesion: 0.25
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 10 - "analyze"
Cohesion: 0.15
Nodes (15): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+7 more)

### Community 11 - "rank"
Cohesion: 0.18
Nodes (10): rank(), reassess(), reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 14 - "infrastructure/__init__.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "Background"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "evaluate"
Cohesion: 0.12
Nodes (12): Rule, RuleRepository, Truth, scores_for(), validate_scores(), evaluate(), infer(), InferenceResult (+4 more)

### Community 21 - "solve"
Cohesion: 0.10
Nodes (23): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_word_answers_are_local_explained_and_overridden_by_measurements() (+15 more)

### Community 22 - "text.py"
Cohesion: 0.13
Nodes (13): Constraint, _clause_start(), _known_objects(), _morphology(), _negated_before(), _negated_token_indices(), _positive_text(), _sentence_end() (+5 more)

### Community 23 - "matrix_review.py"
Cohesion: 0.25
Nodes (13): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+5 more)

### Community 24 - "test_synthesis.py"
Cohesion: 0.20
Nodes (5): applicable_questions(), test_gui_edit_affects_application_analysis(), test_config_from_db_and_gui(), test_explicit_equivalence_and_general_text(), test_render_and_replay()

### Community 25 - "0007_server_goal.py"
Cohesion: 0.21
Nodes (12): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _extract_change(), _extract_characteristics(), _extract_components(), _extract_problem() (+4 more)

### Community 26 - "pytest"
Cohesion: 0.09
Nodes (31): apply_overrides(), assess_principles(), PrincipleAssessment, ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold() (+23 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "main.py"
Cohesion: 0.12
Nodes (3): boolean_box(), Skip, Rating

### Community 29 - "sqlalchemy"
Cohesion: 0.09
Nodes (11): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+3 more)

### Community 30 - "main"
Cohesion: 0.18
Nodes (7): data_directory(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 31 - "Архитектурные решения"
Cohesion: 0.12
Nodes (16): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+8 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "rule_editor.py"
Cohesion: 0.17
Nodes (7): normalized_fact(), _question_rules(), workbook_scenario_questions(), evidence(), priority(), _calculate(), _load_questions()

### Community 36 - "MainWindow"
Cohesion: 0.12
Nodes (29): MainWindow, test_effects_from_knowledge_tab(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered(), test_ambiguous_domain_is_shown_for_user_selection() (+21 more)

### Community 37 - "EvaluationDialog"
Cohesion: 0.15
Nodes (5): EvaluationDialog, test_answer_without_numbers_recalculates_and_can_be_cleared(), test_details_clear_removes_text_fields(), test_dialog_filters_then_restores_and_resets(), edit()

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.40
Nodes (5): graphify, Границы продукта, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.22
Nodes (9): В каком порядке показаны варианты, Как уточнить решение, Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Предварительные оценки всех 421 решений, Пример с охлаждением процессора, Проверка ограничений (+1 more)

### Community 40 - "Происхождение данных матрицы"
Cohesion: 0.50
Nodes (4): Происхождение данных матрицы, Сверка 63 ячеек по четырём публикациям, Сверка всей сетки 39 × 39, Сверка с TRIZ Akademie, 11 декабря 2026 года

### Community 41 - "19. Пользовательский интерфейс"
Cohesion: 0.40
Nodes (5): 19.1. Решение задачи, 19.2. Результаты, 19.3. База знаний, 19.4. Настройки, 19. Пользовательский интерфейс

### Community 42 - "23. Тестирование"
Cohesion: 0.40
Nodes (5): 23.1. Модульные тесты, 23.2. Интеграционные тесты, 23.3. Тестирование базы знаний, 23.4. Научная апробация, 23. Тестирование

### Community 43 - "Уточняющие вопросы (§ 9)"
Cohesion: 0.67
Nodes (3): Пример, Создание вопроса, Уточняющие вопросы (§ 9)

### Community 44 - "6. Модуль анализа естественного языка"
Cohesion: 0.50
Nodes (4): 6.1. Предварительная обработка, 6.2. Извлечение характеристик задачи, 6.3. Распознавание языковых конструкций, 6. Модуль анализа естественного языка

### Community 45 - "8. Модуль выявления противоречий"
Cohesion: 0.50
Nodes (4): 8.1. Техническое противоречие, 8.2. Физическое противоречие, 8.3. Обобщённое противоречие, 8. Модуль выявления противоречий

### Community 46 - "Формирование решений по § 13"
Cohesion: 0.50
Nodes (4): Настройка шаблона, От задачи к варианту, Повторы и совместимость, Формирование решений по § 13

### Community 47 - "Импорт словаря Excel"
Cohesion: 0.50
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "10. База знаний ТРИЗ"
Cohesion: 0.67
Nodes (3): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ

### Community 59 - "RuleDialog"
Cohesion: 0.17
Nodes (4): delete_rule(), set_rule_enabled(), RuleDialog, test_rule_creation_and_linked_template()

### Community 60 - "xlsx_dictionary.py"
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 62 - "seed_principles"
Cohesion: 0.18
Nodes (12): seed_principles(), test_workbook_synthetic_cases(), test_all_workbook_rules_require_both_confirmations(), test_conditional_pickup_in_window(), test_scenario_questions_prioritize_matching_object_and_goal_without_confirming(), test_workbook_two_step_flow_in_window(), conditions(), test_confirmations_and_reimport() (+4 more)

### Community 63 - "test_effects.py"
Cohesion: 0.07
Nodes (14): Catalog, Effect, load_catalog(), Original, _Review, _Revision, EffectsDialog, _filter() (+6 more)

### Community 65 - "infrastructure/models.py"
Cohesion: 0.19
Nodes (7): Base, MatrixPrinciple, Principle, PrincipleReference, seed_principle_references(), test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 67 - "extract_quantities"
Cohesion: 0.13
Nodes (17): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+9 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "database.py"
Cohesion: 0.15
Nodes (3): old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 71 - "xlsx_scenarios.py"
Cohesion: 0.26
Nodes (6): _rows(), parse_scenarios(), indexed(), scenario_prompts(), _verify(), _yes()

### Community 74 - "._invalidate_display"
Cohesion: 0.16
Nodes (3): test_limits_priority_and_unknown(), test_threshold_reassesses_without_reanalysis(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 75 - "seed_domains"
Cohesion: 0.20
Nodes (13): seed_domains(), create_rule(), create_template(), initialize_knowledge(), test_create_and_delete_rule_through_dialog(), test_custom_domain_case_is_ignored(), test_custom_rule_created_using_form(), test_custom_rule_question_supports_another_domain() (+5 more)

### Community 76 - "TemplateDialog"
Cohesion: 0.19
Nodes (5): validate_text(), TemplateDialog, test_expert_persistence_and_session_priority(), test_invalid_tokens(), test_create_and_delete_through_dialog()

### Community 77 - "test_xlsx_dictionary.py"
Cohesion: 0.36
Nodes (4): data(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 79 - "create_database_engine"
Cohesion: 0.21
Nodes (11): create_database_engine(), migrate(), test_constructor_dialog_adds_and_updates(), test_main_window_uses_saved_constructions(), _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising() (+3 more)

### Community 80 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 403 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `seed_parameters` to `DEVELOPMENT_PLAN.md`, `0007_server_goal.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.185) - this node is a cross-community bridge._
- **Are the 60 inferred relationships involving `MainWindow` (e.g. with `Background` and `test_main_window_uses_saved_constructions()`) actually correct?**
  _`MainWindow` has 60 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_engine.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14210526315789473 - nodes in this community are weakly interconnected._
- **Why does `14 декабря 2026 — анализ текста по §6–8` connect `0007_server_goal.py` to `seed_parameters`?**
  _High betweenness centrality (0.175) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `analyze()` (e.g. with `Construction` and `Bound`) actually correct?**
  _`analyze()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `seed_parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._