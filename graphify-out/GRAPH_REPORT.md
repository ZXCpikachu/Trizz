# Graph Report - triz  (2026-12-19)

## Corpus Check
- 118 files · ~189,003 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 1183 nodes · 3294 edges · 77 communities (53 shown, 24 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 557 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `23c11d64`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- seed_parameters
- SolutionTemplate
- Principle
- MainWindow
- main.py
- test_evaluation.py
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
- sqlalchemy
- main
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- test_xlsx_scenarios.py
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
- create_database_engine
- test_effects.py
- test_selection.py
- infrastructure/models.py
- ._invalidate_display
- extract_quantities
- Альтернативные решения для 200 сценариев
- database.py
- DictionaryButton
- xlsx_scenarios.py
- FactCard
- ._invalidate_display
- seed_domains
- test_db_errors.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 118 edges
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

## Communities (77 total, 24 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.21
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 1 - "seed_parameters"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "SolutionTemplate"
Cohesion: 0.20
Nodes (11): validate_text(), ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template(), TemplateDialog (+3 more)

### Community 3 - "Principle"
Cohesion: 0.13
Nodes (24): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), seed_classical_matrix(), Base, KnowledgeSource, MatrixCell (+16 more)

### Community 4 - "MainWindow"
Cohesion: 0.19
Nodes (9): Contradiction, _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements(), _separation(), negated_after() (+1 more)

### Community 5 - "main.py"
Cohesion: 0.12
Nodes (19): ConstructionDialog, _compiled(), Construction, detect_custom(), validate_construction(), create_construction(), delete_construction(), _ensure_unique() (+11 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.12
Nodes (14): Measure, quantitative_requirements(), task_requirements(), test_bad_inputs_and_unscored_options(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_word_answers_are_local_explained_and_overridden_by_measurements() (+6 more)

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "domain/models.py"
Cohesion: 0.17
Nodes (14): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+6 more)

### Community 9 - "Domain"
Cohesion: 0.17
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.12
Nodes (17): analyze(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+9 more)

### Community 11 - "rank"
Cohesion: 0.18
Nodes (12): rank(), compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 14 - "infrastructure/__init__.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "Background"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "evaluate"
Cohesion: 0.15
Nodes (13): Rule, RuleRepository, Truth, evaluate(), infer(), InferenceResult, invert(), leaves() (+5 more)

### Community 21 - "solve"
Cohesion: 0.12
Nodes (21): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits(), test_render_and_replay(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+13 more)

### Community 22 - "workbook_lexicon.py"
Cohesion: 0.14
Nodes (10): normalized_fact(), _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), workbook_scenario_questions() (+2 more)

### Community 23 - "matrix_review.py"
Cohesion: 0.22
Nodes (10): Rating, clean(), context(), identity(), normalized(), render(), block(), fill() (+2 more)

### Community 24 - "ProductionRule"
Cohesion: 0.24
Nodes (5): applicable_questions(), enabled_fact_questions(), _question_rules(), test_question_requires_enabled_template_and_principle(), test_config_from_db_and_gui()

### Community 25 - "0007_server_goal.py"
Cohesion: 0.13
Nodes (21): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _extract_change(), _extract_characteristics() (+13 more)

### Community 26 - "pytest"
Cohesion: 0.13
Nodes (22): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+14 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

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

### Community 35 - "test_xlsx_scenarios.py"
Cohesion: 0.22
Nodes (9): scenario_prompts(), _calculate(), _load_questions(), conditions(), test_confirmations_and_reimport(), test_question_branch_correction(), test_reimport_enriches_details_without_overwriting_existing_data(), test_scenario_prompts_ignore_controlled_fact_case() (+1 more)

### Community 36 - "MainWindow"
Cohesion: 0.11
Nodes (27): MainWindow, test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_missing_context_unlocks_and_closes_branch(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation() (+19 more)

### Community 37 - "EvaluationDialog"
Cohesion: 0.24
Nodes (3): EvaluationDialog, test_details_clear_removes_text_fields(), test_expert_persistence_and_session_priority()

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
Cohesion: 0.19
Nodes (5): delete_rule(), set_rule_enabled(), RuleDialog, test_custom_rule_created_using_form(), test_rule_creation_and_linked_template()

### Community 60 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (17): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+9 more)

### Community 62 - "create_database_engine"
Cohesion: 0.12
Nodes (29): create_database_engine(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), seed_principle_references(), seed_principles(), initialize_knowledge(), test_draft_scores_are_fallbacks_for_unchanged_templates() (+21 more)

### Community 63 - "test_effects.py"
Cohesion: 0.08
Nodes (13): Catalog, Effect, load_catalog(), Original, _Review, _Revision, EffectsDialog, _filter() (+5 more)

### Community 64 - "test_selection.py"
Cohesion: 0.13
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 65 - "infrastructure/models.py"
Cohesion: 0.13
Nodes (3): PrincipleReference, make_book(), test_bad_row_rejected_before_writes()

### Community 67 - "extract_quantities"
Cohesion: 0.21
Nodes (11): Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_comparison_negation_and_unit_prefixes(), test_contrast_closes_negated_limit_scope(), test_extract_numbers_units_boundaries_and_original_offsets() (+3 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "database.py"
Cohesion: 0.15
Nodes (3): old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 71 - "xlsx_scenarios.py"
Cohesion: 0.27
Nodes (5): _rows(), parse_scenarios(), indexed(), _verify(), _yes()

### Community 75 - "seed_domains"
Cohesion: 0.15
Nodes (11): seed_domains(), create_rule(), test_gui_edit_affects_application_analysis(), test_seed_edit_and_classification_preserve_user_changes(), test_custom_domain_case_is_ignored(), test_custom_rule_question_supports_another_domain(), test_invalid_condition(), test_only_enabled_conditions_are_asked() (+3 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.53
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 406 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `seed_parameters` to `DEVELOPMENT_PLAN.md`, `0007_server_goal.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.178) - this node is a cross-community bridge._
- **Are the 59 inferred relationships involving `MainWindow` (e.g. with `Background` and `EffectsDialog`) actually correct?**
  _`MainWindow` has 59 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `seed_parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._
- **Why does `14 декабря 2026 — анализ текста по §6–8` connect `0007_server_goal.py` to `seed_parameters`?**
  _High betweenness centrality (0.168) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `analyze()` (e.g. with `Construction` and `Bound`) actually correct?**
  _`analyze()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Principle` be split into smaller, more focused modules?**
  _Cohesion score 0.12858464384828863 - nodes in this community are weakly interconnected._