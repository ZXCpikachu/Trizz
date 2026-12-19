# Graph Report - triz  (2026-12-19)

## Corpus Check
- 119 files · ~192,931 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 1203 nodes · 3306 edges · 83 communities (58 shown, 25 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 545 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `aaa8a5bd`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- workbook_lexicon.py
- seed_parameters
- TemplateDialog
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
- sqlalchemy_orm
- workflow.py
- test_selection.py
- 0007_server_goal.py
- main.py
- Техническое задание на разработку TRIZ DSS
- test_field_cases.py
- sqlalchemy
- main
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- load_workbook_lexicon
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
- SolutionTemplate
- test_config_from_db_and_gui
- test_effects.py
- test_engine.py
- infrastructure/models.py
- extract_quantities
- Альтернативные решения для 200 сценариев
- rule_editor.py
- DictionaryButton
- xlsx_scenarios.py
- test_dialog_filters_then_restores_and_resets
- ._invalidate_display
- seed_domains
- create_database_engine
- construction_dialog.py
- test_typed_questions.py
- seed_principles
- 0007_server_goal.py
- test_db_errors.py
- test_answer_without_numbers_recalculates_and_can_be_cleared

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 123 edges
2. `create_database_engine()` - 73 edges
3. `analyze()` - 71 edges
4. `solve()` - 71 edges
5. `migrate()` - 69 edges
6. `Журнал работ` - 60 edges
7. `seed_principles()` - 49 edges
8. `seed_expert_knowledge()` - 33 edges
9. `Техническое задание на разработку TRIZ DSS` - 29 edges
10. `SolutionTemplate` - 26 edges

## Surprising Connections (you probably didn't know these)
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `test_bad_inputs_and_unscored_options()` --calls--> `solve()`  [INFERRED]
  tests/test_evaluation.py → src/triz_dss/engine/workflow.py
- `test_word_answers_are_local_explained_and_overridden_by_measurements()` --calls--> `solve()`  [INFERRED]
  tests/test_evaluation.py → src/triz_dss/engine/workflow.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `AnalysisSession`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `FactMeta`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py

## Import Cycles
- None detected.

## Communities (83 total, 25 thin omitted)

### Community 0 - "workbook_lexicon.py"
Cohesion: 0.19
Nodes (6): _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation()

### Community 1 - "seed_parameters"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "TemplateDialog"
Cohesion: 0.23
Nodes (4): TemplateDialog, test_expert_persistence_and_session_priority(), test_create_and_delete_through_dialog(), test_template_editor_validation_and_persistence()

### Community 3 - "Principle"
Cohesion: 0.17
Nodes (21): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), seed_classical_matrix(), KnowledgeSource, MatrixCell, MatrixPrinciple (+13 more)

### Community 4 - "MainWindow"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "main.py"
Cohesion: 0.16
Nodes (13): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+5 more)

### Community 6 - "xlsx_dictionary.py"
Cohesion: 0.18
Nodes (14): LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary(), test_preview_is_read_only_and_import_idempotent(), conditions() (+6 more)

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "domain/models.py"
Cohesion: 0.14
Nodes (16): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+8 more)

### Community 9 - "Domain"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.12
Nodes (17): analyze(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+9 more)

### Community 11 - "rank"
Cohesion: 0.15
Nodes (13): rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, RankingTests (+5 more)

### Community 14 - "infrastructure/__init__.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "Background"
Cohesion: 0.15
Nodes (3): Background, _Job, _Signals

### Community 20 - "evaluate"
Cohesion: 0.16
Nodes (12): Rule, RuleRepository, evaluate(), infer(), InferenceResult, leaves(), _collect_evidence(), _domain_values() (+4 more)

### Community 21 - "solve"
Cohesion: 0.13
Nodes (19): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits(), test_render_and_replay(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+11 more)

### Community 22 - "sqlalchemy_orm"
Cohesion: 0.14
Nodes (5): _refresh_metric(), test_bad_inputs_and_unscored_options(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_word_answers_are_local_explained_and_overridden_by_measurements()

### Community 23 - "workflow.py"
Cohesion: 0.30
Nodes (9): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+1 more)

### Community 24 - "test_selection.py"
Cohesion: 0.22
Nodes (10): assess_principles(), PrincipleAssessment, reassess(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 25 - "0007_server_goal.py"
Cohesion: 0.13
Nodes (22): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _engineering_context(), _extract_change() (+14 more)

### Community 26 - "main.py"
Cohesion: 0.06
Nodes (26): boolean_box(), Skip, TypedAnswer, apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights() (+18 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "test_field_cases.py"
Cohesion: 0.18
Nodes (6): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions(), test_full_startup_initializes_isolated_database()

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

### Community 35 - "load_workbook_lexicon"
Cohesion: 0.21
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 36 - "MainWindow"
Cohesion: 0.11
Nodes (22): test_effects_from_knowledge_tab(), test_solution_window_explains_unchecked_limits(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_clarification_wizard_shows_progress_and_reason() (+14 more)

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
Cohesion: 0.24
Nodes (3): set_rule_enabled(), RuleDialog, test_rule_creation_and_linked_template()

### Community 60 - "xlsx_dictionary.py"
Cohesion: 0.22
Nodes (10): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+2 more)

### Community 61 - "SolutionTemplate"
Cohesion: 0.32
Nodes (7): validate_text(), ProductionRule, SolutionTemplate, delete_template(), list_templates(), update_template(), test_invalid_tokens()

### Community 62 - "test_config_from_db_and_gui"
Cohesion: 0.24
Nodes (5): applicable_questions(), enabled_fact_questions(), _question_rules(), test_config_from_db_and_gui(), test_workbook_synthetic_cases()

### Community 63 - "test_effects.py"
Cohesion: 0.09
Nodes (12): Catalog, Effect, load_catalog(), Original, _Review, _Revision, EffectsDialog, _filter() (+4 more)

### Community 65 - "infrastructure/models.py"
Cohesion: 0.16
Nodes (7): Base, Principle, PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 67 - "extract_quantities"
Cohesion: 0.12
Nodes (20): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+12 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "rule_editor.py"
Cohesion: 0.14
Nodes (3): delete_rule(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules()

### Community 71 - "xlsx_scenarios.py"
Cohesion: 0.15
Nodes (10): normalized_fact(), workbook_scenario_questions(), evidence(), priority(), _rows(), parse_scenarios(), indexed(), scenario_prompts() (+2 more)

### Community 74 - "._invalidate_display"
Cohesion: 0.19
Nodes (4): MainWindow, test_limits_priority_and_unknown(), test_threshold_reassesses_without_reanalysis(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 75 - "seed_domains"
Cohesion: 0.19
Nodes (15): seed_domains(), create_rule(), create_template(), test_gui_edit_affects_application_analysis(), test_seed_edit_and_classification_preserve_user_changes(), test_custom_domain_case_is_ignored(), test_custom_rule_created_using_form(), test_custom_rule_question_supports_another_domain() (+7 more)

### Community 76 - "create_database_engine"
Cohesion: 0.16
Nodes (15): create_database_engine(), migrate(), initialize_knowledge(), test_constructor_dialog_adds_and_updates(), test_main_window_uses_saved_constructions(), test_server_risk_questions_and_priority(), field_engine(), test_upgrade_variant_rules() (+7 more)

### Community 78 - "test_typed_questions.py"
Cohesion: 0.25
Nodes (4): test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered()

### Community 79 - "seed_principles"
Cohesion: 0.19
Nodes (16): load_expert_knowledge(), seed_expert_knowledge(), seed_principles(), test_draft_scores_are_fallbacks_for_unchanged_templates(), test_disabled_principle_removes_linked_recommendation(), test_empty_database_does_not_fall_back_to_builtin_rules(), test_non_server_scenarios_require_answers_and_preserve_edits(), test_seed_adds_new_hypotheses_without_overwriting_existing_data() (+8 more)

### Community 80 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

### Community 81 - "test_db_errors.py"
Cohesion: 0.53
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 407 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `seed_parameters` to `DEVELOPMENT_PLAN.md`, `0007_server_goal.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.188) - this node is a cross-community bridge._
- **Are the 64 inferred relationships involving `MainWindow` (e.g. with `Background` and `test_main_window_uses_saved_constructions()`) actually correct?**
  _`MainWindow` has 64 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `seed_parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._
- **Why does `14 декабря 2026 — анализ текста по §6–8` connect `0007_server_goal.py` to `seed_parameters`?**
  _High betweenness centrality (0.179) - this node is a cross-community bridge._
- **Are the 51 inferred relationships involving `create_database_engine()` (e.g. with `test_server_from_input_to_explanation_and_weights()` and `test_construction_storage_validates_and_loads_only_enabled()`) actually correct?**
  _`create_database_engine()` has 51 INFERRED edges - model-reasoned connections that need verification._
- **Should `MainWindow` be split into smaller, more focused modules?**
  _Cohesion score 0.14532019704433496 - nodes in this community are weakly interconnected._