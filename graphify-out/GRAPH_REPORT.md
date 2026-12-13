# Graph Report - Trizz  (2026-12-14)

## Corpus Check
- 112 files · ~92,841 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 909 nodes · 2550 edges · 55 communities (37 shown, 18 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 294 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2afd813f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- selection.py
- Журнал работ
- infrastructure/models.py
- create_database_engine
- infrastructure/models.py
- answer_widget.py
- measurements.py
- domain_repository.py
- evaluate
- json
- analyze
- ranking.py
- triz-dss
- main.py
- PrincipleDialog
- solve
- test_startup.py
- rule_editor.py
- main.py
- seed_principle_references
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- workflow.py
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- EvaluationDialog
- MainWindow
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
- xlsx_dictionary.py
- xlsx_scenarios.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 93 edges
2. `solve()` - 61 edges
3. `create_database_engine()` - 59 edges
4. `migrate()` - 58 edges
5. `Журнал работ` - 52 edges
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
- `test_gui_edit_affects_application_analysis()` --uses--> `DomainDialog`  [INFERRED]
  tests/test_domain_repository.py → src/triz_dss/domain_dialog.py
- `test_dialog_filters_then_restores_and_resets()` --uses--> `EvaluationDialog`  [INFERRED]
  tests/test_evaluation.py → src/triz_dss/evaluation_dialog.py

## Import Cycles
- None detected.

## Communities (55 total, 18 thin omitted)

### Community 0 - "selection.py"
Cohesion: 0.24
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "Журнал работ"
Cohesion: 0.04
Nodes (50): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+42 more)

### Community 2 - "infrastructure/models.py"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 3 - "create_database_engine"
Cohesion: 0.06
Nodes (50): create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), ApplicationSetting, applicable_questions() (+42 more)

### Community 4 - "infrastructure/models.py"
Cohesion: 0.20
Nodes (6): Base, Principle, SolutionTemplate, delete_template(), list_templates(), update_template()

### Community 6 - "measurements.py"
Cohesion: 0.10
Nodes (21): apply_overrides(), quantitative_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_unknown_override_rejected() (+13 more)

### Community 7 - "domain_repository.py"
Cohesion: 0.19
Nodes (10): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), DomainKeyword (+2 more)

### Community 8 - "evaluate"
Cohesion: 0.20
Nodes (9): Rule, Truth, evaluate(), infer(), InferenceResult, invert(), leaves(), _rule() (+1 more)

### Community 9 - "json"
Cohesion: 0.13
Nodes (14): conditions(), test_question_branch_correction(), test_reimport_enriches_details_without_overwriting_existing_data(), test_scenario_prompts_ignore_controlled_fact_case(), write_case(), main(), normalize(), main() (+6 more)

### Community 10 - "analyze"
Cohesion: 0.05
Nodes (38): Constraint, Contradiction, detect_general(), detect_physical(), classify_domains(), DomainCandidate, negated_after(), negated_tail() (+30 more)

### Community 11 - "ranking.py"
Cohesion: 0.18
Nodes (12): rank(), Rating, compatible_pairs(), Recommendation, reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 19 - "main.py"
Cohesion: 0.13
Nodes (9): AnalysisSession, RuleRepository, Measure, task_requirements(), test_bad_inputs_and_unscored_options(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts() (+1 more)

### Community 21 - "solve"
Cohesion: 0.12
Nodes (19): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits(), test_render_and_replay(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+11 more)

### Community 22 - "test_startup.py"
Cohesion: 0.17
Nodes (3): old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 23 - "rule_editor.py"
Cohesion: 0.18
Nodes (9): normalized_fact(), ProductionRule, delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), workbook_scenario_questions(), evidence() (+1 more)

### Community 25 - "seed_principle_references"
Cohesion: 0.36
Nodes (4): PrincipleReference, seed_principle_references(), test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.18
Nodes (12): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+4 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.09
Nodes (14): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+6 more)

### Community 30 - "workflow.py"
Cohesion: 0.17
Nodes (13): assess_principles(), PrincipleAssessment, clean(), context(), identity(), normalized(), render(), block() (+5 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.15
Nodes (13): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+5 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.05
Nodes (33): boolean_box(), MainWindow, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_dialog_filters_then_restores_and_resets(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared() (+25 more)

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

### Community 62 - "xlsx_dictionary.py"
Cohesion: 0.16
Nodes (10): DictionaryButton, DictionaryJob, Domain, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases() (+2 more)

### Community 63 - "xlsx_scenarios.py"
Cohesion: 0.23
Nodes (6): _rows(), parse_scenarios(), indexed(), scenario_prompts(), _verify(), _yes()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 330 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `EvaluationDialog`, `create_database_engine`, `domain_repository.py`, `json`, `analyze`, `ranking.py`, `PrincipleDialog`, `main.py`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **Are the 48 inferred relationships involving `MainWindow` (e.g. with `DomainDialog` and `EvaluationDialog`) actually correct?**
  _`MainWindow` has 48 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.04 - nodes in this community are weakly interconnected._
- **Why does `solve()` connect `solve` to `create_database_engine`, `MainWindow`, `measurements.py`, `evaluate`, `ranking.py`, `main.py`, `main.py`, `domain/models.py`, `workflow.py`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `solve()` (e.g. with `ConstraintStatus` and `Rule`) actually correct?**
  _`solve()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `infrastructure/models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14518002322880372 - nodes in this community are weakly interconnected._