# Graph Report - Trizz  (2026-12-14)

## Corpus Check
- 116 files · ~95,281 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 955 nodes · 2677 edges · 62 communities (41 shown, 21 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 305 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7680bdb6`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- selection.py
- Журнал работ
- infrastructure/models.py
- create_database_engine
- re
- answer_widget.py
- test_evaluation.py
- domain_repository.py
- evaluate
- json
- analyze
- ranking.py
- domains.py
- triz-dss
- test_solution_measurements.py
- PrincipleDialog
- solve
- load_workbook_lexicon
- main.py
- text.py
- pytest
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- xlsx_dictionary.py
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- test_selection.py
- MainWindow
- FactCard
- Инструкции для работы над TRIZ DSS
- Оценка решений по § 14–16
- Происхождение данных матрицы
- 19. Пользовательский интерфейс
- 23. Тестирование
- QUESTIONS.md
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
- EvaluationDialog
- test_xlsx_dictionary.py
- workbook_lexicon.py
- 0007_server_goal.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 101 edges
2. `solve()` - 65 edges
3. `create_database_engine()` - 61 edges
4. `migrate()` - 60 edges
5. `Журнал работ` - 54 edges
6. `analyze()` - 45 edges
7. `seed_principles()` - 45 edges
8. `ProductionRule` - 30 edges
9. `SolutionTemplate` - 30 edges
10. `Техническое задание на разработку TRIZ DSS` - 29 edges

## Surprising Connections (you probably didn't know these)
- `test_physical_contradiction_is_shown_in_window()` --uses--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_weight_changes_do_not_reanalyze()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py
- `test_bad_inputs_and_unscored_options()` --calls--> `solve()`  [EXTRACTED]
  tests/test_evaluation.py → src/triz_dss/engine/workflow.py
- `test_migration_and_matrix_import()` --uses--> `Principle`  [INFERRED]
  tests/test_database.py → src/triz_dss/infrastructure/models.py

## Import Cycles
- None detected.

## Communities (62 total, 21 thin omitted)

### Community 0 - "selection.py"
Cohesion: 0.24
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "Журнал работ"
Cohesion: 0.04
Nodes (52): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+44 more)

### Community 2 - "infrastructure/models.py"
Cohesion: 0.09
Nodes (29): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+21 more)

### Community 3 - "create_database_engine"
Cohesion: 0.06
Nodes (61): validate_text(), create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), Principle (+53 more)

### Community 4 - "re"
Cohesion: 0.25
Nodes (5): Contradiction, detect_general(), detect_physical(), negated_after(), negated_tail()

### Community 6 - "test_evaluation.py"
Cohesion: 0.21
Nodes (11): Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_comparison_negation_and_unit_prefixes(), test_contrast_closes_negated_limit_scope(), test_extract_numbers_units_boundaries_and_original_offsets() (+3 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 8 - "evaluate"
Cohesion: 0.18
Nodes (8): Rule, RuleRepository, evaluate(), infer(), InferenceResult, invert(), leaves(), RuleTests

### Community 9 - "json"
Cohesion: 0.17
Nodes (10): conditions(), main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers() (+2 more)

### Community 10 - "analyze"
Cohesion: 0.17
Nodes (10): analyze(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence(), test_physical_contradiction_is_shown_in_window(), test_server_conflict_is_not_duplicated_as_general() (+2 more)

### Community 11 - "ranking.py"
Cohesion: 0.16
Nodes (14): rank(), Rating, PrincipleAssessment, compatible_pairs(), reassess(), Recommendation, reweight(), WorkflowResult (+6 more)

### Community 14 - "domains.py"
Cohesion: 0.20
Nodes (6): classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence()

### Community 19 - "test_solution_measurements.py"
Cohesion: 0.13
Nodes (12): AnalysisSession, Measure, quantitative_requirements(), task_requirements(), test_bad_inputs_and_unscored_options(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts() (+4 more)

### Community 21 - "solve"
Cohesion: 0.09
Nodes (33): textual_requirements(), clean(), context(), identity(), normalized(), render(), block(), fill() (+25 more)

### Community 22 - "load_workbook_lexicon"
Cohesion: 0.22
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 23 - "main.py"
Cohesion: 0.15
Nodes (6): normalized_fact(), enabled_fact_questions(), _question_rules(), workbook_scenario_questions(), evidence(), priority()

### Community 25 - "text.py"
Cohesion: 0.21
Nodes (8): Constraint, _clause_start(), _morphology(), _negated_before(), _negated_token_indices(), _sentence_end(), Token, tokenize()

### Community 26 - "pytest"
Cohesion: 0.13
Nodes (16): apply_overrides(), ApplicationSetting, load_threshold(), load_weights(), save_threshold(), save_weights(), validate_threshold(), validate_weights() (+8 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.14
Nodes (15): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+7 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (11): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+3 more)

### Community 30 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (11): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+3 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.14
Nodes (14): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+6 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "test_selection.py"
Cohesion: 0.26
Nodes (8): assess_principles(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence(), test_threshold_is_configurable_and_reassessment_keeps_recommendations(), test_unknown_rule_and_missing_fact_stay_unknown()

### Community 36 - "MainWindow"
Cohesion: 0.05
Nodes (35): boolean_box(), MainWindow, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_dialog_filters_then_restores_and_resets(), edit() (+27 more)

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.40
Nodes (5): graphify, Границы продукта, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.40
Nodes (5): Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Пример с охлаждением процессора, Проверка ограничений

### Community 40 - "Происхождение данных матрицы"
Cohesion: 0.40
Nodes (4): Происхождение данных матрицы, Сверка 63 ячеек по четырём публикациям, Сверка всей сетки 39 × 39, Сверка с TRIZ Akademie, 11 декабря 2026 года

### Community 41 - "19. Пользовательский интерфейс"
Cohesion: 0.40
Nodes (5): 19.1. Решение задачи, 19.2. Результаты, 19.3. База знаний, 19.4. Настройки, 19. Пользовательский интерфейс

### Community 42 - "23. Тестирование"
Cohesion: 0.40
Nodes (5): 23.1. Модульные тесты, 23.2. Интеграционные тесты, 23.3. Тестирование базы знаний, 23.4. Научная апробация, 23. Тестирование

### Community 43 - "QUESTIONS.md"
Cohesion: 0.67
Nodes (3): Пример, Создание вопроса, Уточняющие вопросы (§ 9)

### Community 44 - "6. Модуль анализа естественного языка"
Cohesion: 0.50
Nodes (4): 6.1. Предварительная обработка, 6.2. Извлечение характеристик задачи, 6.3. Распознавание языковых конструкций, 6. Модуль анализа естественного языка

### Community 45 - "8. Модуль выявления противоречий"
Cohesion: 0.50
Nodes (4): 8.1. Техническое противоречие, 8.2. Физическое противоречие, 8.3. Обобщённое противоречие, 8. Модуль выявления противоречий

### Community 46 - "Формирование решений по § 13"
Cohesion: 0.40
Nodes (4): Настройка шаблона, От задачи к варианту, Повторы и совместимость, Формирование решений по § 13

### Community 47 - "Импорт словаря Excel"
Cohesion: 0.50
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "10. База знаний ТРИЗ"
Cohesion: 0.67
Nodes (3): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ

### Community 58 - "test_xlsx_dictionary.py"
Cohesion: 0.36
Nodes (4): data(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 59 - "workbook_lexicon.py"
Cohesion: 0.36
Nodes (4): _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation()

### Community 61 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 340 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `test_xlsx_dictionary.py`, `analyze`, `ranking.py`, `main.py`, `pytest`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 50 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `Principle`) actually correct?**
  _`MainWindow` has 50 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.038461538461538464 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `solve` to `test_selection.py`, `MainWindow`, `create_database_engine`, `evaluate`, `ranking.py`, `test_solution_measurements.py`, `main.py`, `domain/models.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `create_database_engine()` (e.g. with `test_corrupt_saved_weights_fall_back_without_overwrite()` and `test_gui_threshold_survives_reopening()`) actually correct?**
  _`create_database_engine()` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `infrastructure/models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09344262295081968 - nodes in this community are weakly interconnected._