# Graph Report - triz  (2026-12-19)

## Corpus Check
- 114 files · ~176,207 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 1152 nodes · 3231 edges · 68 communities (47 shown, 21 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 547 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f72f5904`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- seed_parameters
- SolutionTemplate
- create_database_engine
- MainWindow
- main.py
- measurements.py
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
- workbook_lexicon.py
- matrix_review.py
- ProductionRule
- 0007_server_goal.py
- pytest
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- main
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- normalized_fact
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
- .evaluate_solution
- RuleDialog
- xlsx_dictionary.py
- TypedAnswer
- main.py
- Альтернативные решения для 200 сценариев
- ._solutions
- sqlalchemy_orm
- test_db_errors.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 114 edges
2. `analyze()` - 71 edges
3. `solve()` - 71 edges
4. `create_database_engine()` - 70 edges
5. `migrate()` - 68 edges
6. `Журнал работ` - 60 edges
7. `seed_principles()` - 48 edges
8. `SolutionTemplate` - 31 edges
9. `seed_expert_knowledge()` - 31 edges
10. `ProductionRule` - 30 edges

## Surprising Connections (you probably didn't know these)
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `test_physical_contradiction_is_shown_in_window()` --uses--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_changing_task_clears_previous_answers()` --uses--> `MainWindow`  [INFERRED]
  tests/test_ui.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (68 total, 21 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.25
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 1 - "seed_parameters"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "SolutionTemplate"
Cohesion: 0.20
Nodes (8): validate_text(), SolutionTemplate, delete_template(), list_templates(), update_template(), TemplateDialog, test_create_and_delete_through_dialog(), test_template_editor_validation_and_persistence()

### Community 3 - "create_database_engine"
Cohesion: 0.06
Nodes (72): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), import_matrix(), lookup_matrix(), MatrixEntry (+64 more)

### Community 4 - "MainWindow"
Cohesion: 0.13
Nodes (14): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+6 more)

### Community 5 - "main.py"
Cohesion: 0.17
Nodes (12): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+4 more)

### Community 6 - "measurements.py"
Cohesion: 0.11
Nodes (22): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+14 more)

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "domain/models.py"
Cohesion: 0.16
Nodes (17): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+9 more)

### Community 9 - "Domain"
Cohesion: 0.17
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (14): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+6 more)

### Community 11 - "rank"
Cohesion: 0.12
Nodes (11): rank(), Rating, reweight(), WorkflowResult, RankingTests, SelectionTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore() (+3 more)

### Community 14 - "infrastructure/__init__.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "Background"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "evaluate"
Cohesion: 0.21
Nodes (10): Rule, evaluate(), infer(), InferenceResult, leaves(), _collect_evidence(), _domain_values(), _fact_keys() (+2 more)

### Community 21 - "solve"
Cohesion: 0.11
Nodes (24): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_trace_only_contains_producers_and_used_facts(), assessment(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+16 more)

### Community 22 - "workbook_lexicon.py"
Cohesion: 0.23
Nodes (5): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation()

### Community 23 - "matrix_review.py"
Cohesion: 0.18
Nodes (13): assess_principles(), PrincipleAssessment, clean(), context(), identity(), normalized(), render(), block() (+5 more)

### Community 24 - "ProductionRule"
Cohesion: 0.26
Nodes (6): ProductionRule, applicable_questions(), delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled()

### Community 25 - "0007_server_goal.py"
Cohesion: 0.11
Nodes (23): 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _extract_change(), _extract_characteristics(), _extract_components() (+15 more)

### Community 26 - "pytest"
Cohesion: 0.12
Nodes (22): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+14 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.17
Nodes (3): RuleRepository, Truth, invert()

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (18): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+10 more)

### Community 30 - "main"
Cohesion: 0.18
Nodes (7): data_directory(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 31 - "Архитектурные решения"
Cohesion: 0.12
Nodes (17): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+9 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "normalized_fact"
Cohesion: 0.21
Nodes (7): normalized_fact(), workbook_scenario_questions(), evidence(), priority(), scenario_prompts(), _calculate(), _load_questions()

### Community 36 - "MainWindow"
Cohesion: 0.10
Nodes (25): test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_missing_context_unlocks_and_closes_branch(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation(), test_analysis_window() (+17 more)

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

### Community 57 - "._process"
Cohesion: 0.16
Nodes (3): boolean_box(), missing_questions(), Question

### Community 60 - "xlsx_dictionary.py"
Cohesion: 0.05
Nodes (36): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+28 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 74 - "._solutions"
Cohesion: 0.19
Nodes (4): MainWindow, test_limits_priority_and_unknown(), test_threshold_reassesses_without_reanalysis(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 75 - "sqlalchemy_orm"
Cohesion: 0.12
Nodes (6): test_bad_inputs_and_unscored_options(), test_measured_effect_has_priority(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_explicit_equivalence_and_general_text(), test_invalid_tokens(), test_render_and_replay()

### Community 79 - "test_db_errors.py"
Cohesion: 0.53
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 397 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `seed_parameters` to `DEVELOPMENT_PLAN.md`, `0007_server_goal.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.167) - this node is a cross-community bridge._
- **Are the 56 inferred relationships involving `MainWindow` (e.g. with `Background` and `test_main_window_uses_saved_constructions()`) actually correct?**
  _`MainWindow` has 56 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `seed_parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._
- **Why does `AnalysisSession` connect `0007_server_goal.py` to `test_engine.py`, `main.py`, `measurements.py`, `analyze`, `._process`, `domain/models.py`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `analyze()` (e.g. with `Construction` and `Bound`) actually correct?**
  _`analyze()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.05676737569435036 - nodes in this community are weakly interconnected._