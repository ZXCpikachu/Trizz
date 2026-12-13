# Graph Report - Trizz  (2026-12-14)

## Corpus Check
- 115 files · ~93,904 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 928 nodes · 2583 edges · 57 communities (38 shown, 19 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 297 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `66cea3fd`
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
- sqlalchemy_orm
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
- normalized_fact
- main.py
- text.py
- settings.py
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- workflow.py
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- apply_overrides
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

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 96 edges
2. `solve()` - 61 edges
3. `create_database_engine()` - 59 edges
4. `migrate()` - 58 edges
5. `Журнал работ` - 53 edges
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
- `test_gui_edit_affects_application_analysis()` --uses--> `MainWindow`  [INFERRED]
  tests/test_domain_repository.py → src/triz_dss/main.py
- `test_custom_domain_case_is_ignored()` --uses--> `MainWindow`  [INFERRED]
  tests/test_rule_editor.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (57 total, 19 thin omitted)

### Community 0 - "selection.py"
Cohesion: 0.20
Nodes (5): missing_questions(), Question, assess_principles(), PrincipleAssessment, SelectionTests

### Community 1 - "Журнал работ"
Cohesion: 0.04
Nodes (51): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+43 more)

### Community 2 - "infrastructure/models.py"
Cohesion: 0.11
Nodes (29): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+21 more)

### Community 3 - "create_database_engine"
Cohesion: 0.06
Nodes (60): EvaluationDialog, create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), ProductionRule (+52 more)

### Community 4 - "re"
Cohesion: 0.25
Nodes (5): Contradiction, detect_general(), detect_physical(), negated_after(), negated_tail()

### Community 6 - "test_evaluation.py"
Cohesion: 0.14
Nodes (14): Measure, Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_bad_inputs_and_unscored_options(), test_measured_effect_has_priority() (+6 more)

### Community 7 - "sqlalchemy_orm"
Cohesion: 0.06
Nodes (23): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+15 more)

### Community 8 - "evaluate"
Cohesion: 0.13
Nodes (9): Rule, RuleRepository, Truth, evaluate(), infer(), InferenceResult, invert(), leaves() (+1 more)

### Community 9 - "json"
Cohesion: 0.10
Nodes (17): _rows(), parse_scenarios(), indexed(), _verify(), _yes(), conditions(), test_question_branch_correction(), write_case() (+9 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (10): analyze(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence(), test_physical_contradiction_is_shown_in_window(), test_server_conflict_is_not_duplicated_as_general() (+2 more)

### Community 11 - "ranking.py"
Cohesion: 0.18
Nodes (12): rank(), Rating, compatible_pairs(), Recommendation, reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 14 - "domains.py"
Cohesion: 0.20
Nodes (6): classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence()

### Community 19 - "test_solution_measurements.py"
Cohesion: 0.20
Nodes (9): quantitative_requirements(), task_requirements(), test_hard_soft_and_numeric_requirements(), test_ambiguous_quantities_do_not_turn_into_solution_measurements(), test_explicit_preference_affects_rating_without_excluding_solution(), test_length_and_volume_use_distinct_units(), test_named_bounds_convert_units_and_preserve_unknown(), test_negated_limits_keep_the_intended_direction() (+1 more)

### Community 21 - "solve"
Cohesion: 0.11
Nodes (22): textual_requirements(), _rule(), solve(), test_eight_scores_are_local_and_reweightable(), test_trace_only_contains_producers_and_used_facts(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits() (+14 more)

### Community 22 - "load_workbook_lexicon"
Cohesion: 0.24
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 23 - "normalized_fact"
Cohesion: 0.16
Nodes (9): normalized_fact(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), workbook_scenario_questions(), evidence() (+1 more)

### Community 25 - "text.py"
Cohesion: 0.26
Nodes (7): Constraint, _clause_start(), _morphology(), _negated_before(), _negated_token_indices(), _sentence_end(), Token

### Community 26 - "settings.py"
Cohesion: 0.31
Nodes (5): ApplicationSetting, load_weights(), save_weights(), validate_weights(), test_invalid_weights_are_rejected()

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.19
Nodes (12): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+4 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (16): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+8 more)

### Community 30 - "workflow.py"
Cohesion: 0.23
Nodes (11): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+3 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.15
Nodes (13): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+5 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 36 - "MainWindow"
Cohesion: 0.05
Nodes (34): boolean_box(), MainWindow, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_dialog_filters_then_restores_and_resets(), edit() (+26 more)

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
Cohesion: 0.50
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

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 339 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `create_database_engine`, `FactCard`, `sqlalchemy_orm`, `json`, `analyze`, `ranking.py`, `main.py`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `MainWindow` (e.g. with `FactCard` and `test_physical_contradiction_is_shown_in_window()`) actually correct?**
  _`MainWindow` has 47 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.0392156862745098 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `solve` to `selection.py`, `create_database_engine`, `MainWindow`, `test_evaluation.py`, `evaluate`, `ranking.py`, `test_solution_measurements.py`, `main.py`, `domain/models.py`, `workflow.py`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `infrastructure/models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11038961038961038 - nodes in this community are weakly interconnected._