# Graph Report - Trizz  (2026-12-18)

## Corpus Check
- 126 files · ~174,220 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 1115 nodes · 3099 edges · 80 communities (48 shown, 32 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 352 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `00efd019`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- load_workbook_lexicon
- Журнал работ
- matrix_review.py
- create_database_engine
- re
- construction_dialog.py
- test_evaluation.py
- matching.py
- Requirement
- verify_matrix_supplement.py
- analyze
- workflow.py
- domains.py
- triz-dss
- infrastructure/models.py
- solve
- text.py
- synthesis.py
- test_startup.py
- text.py
- settings.py
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- normalized_fact
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- test_selection.py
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
- main.py
- PrincipleDialog
- domain_repository.py
- xlsx_dictionary.py
- rule_dialog.py
- FactCard
- .__init__
- Альтернативные решения для 200 сценариев
- .run_solutions
- TypedAnswer
- pytest
- DictionaryButton
- ._render_results
- database.py
- RuleDialog
- apply_overrides
- .enter_solution_measurement
- test_db_errors.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 111 edges
2. `analyze()` - 71 edges
3. `create_database_engine()` - 69 edges
4. `solve()` - 68 edges
5. `migrate()` - 68 edges
6. `Журнал работ` - 60 edges
7. `seed_principles()` - 48 edges
8. `seed_expert_knowledge()` - 31 edges
9. `Техническое задание на разработку TRIZ DSS` - 29 edges
10. `Principle` - 26 edges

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

## Communities (80 total, 32 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.24
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 1 - "Журнал работ"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "matrix_review.py"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 3 - "create_database_engine"
Cohesion: 0.07
Nodes (52): create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), seed_principle_references(), applicable_questions() (+44 more)

### Community 4 - "re"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.15
Nodes (13): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+5 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.11
Nodes (21): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+13 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "Requirement"
Cohesion: 0.21
Nodes (11): _limit(), verified_checks(), check_constraints(), ConstraintCheck, Requirement, risk_conflicts(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation() (+3 more)

### Community 9 - "verify_matrix_supplement.py"
Cohesion: 0.16
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (14): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+6 more)

### Community 11 - "workflow.py"
Cohesion: 0.14
Nodes (13): rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, RankingTests (+5 more)

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 20 - "infrastructure/models.py"
Cohesion: 0.13
Nodes (15): validate_text(), Base, Principle, PrincipleReference, ProductionRule, SolutionTemplate, delete_template(), list_templates() (+7 more)

### Community 21 - "solve"
Cohesion: 0.08
Nodes (24): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_word_answers_are_local_explained_and_overridden_by_measurements() (+16 more)

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (14): Constraint, _clause_start(), _known_objects(), _morphology(), _negated_before(), _negated_token_indices(), _positive_text(), _sentence_end() (+6 more)

### Community 23 - "synthesis.py"
Cohesion: 0.25
Nodes (13): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+5 more)

### Community 25 - "text.py"
Cohesion: 0.21
Nodes (12): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _extract_change(), _extract_characteristics(), _extract_components(), _extract_problem() (+4 more)

### Community 26 - "settings.py"
Cohesion: 0.26
Nodes (12): ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights(), validate_fuzzy_threshold() (+4 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.13
Nodes (12): ConstraintStatus, Rule, RuleRepository, Truth, scores_for(), validate_scores(), evaluate(), infer() (+4 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

### Community 30 - "normalized_fact"
Cohesion: 0.14
Nodes (9): normalized_fact(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), enabled_fact_questions(), _question_rules(), workbook_scenario_questions(), evidence() (+1 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.12
Nodes (16): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+8 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "test_selection.py"
Cohesion: 0.20
Nodes (10): assess_principles(), PrincipleAssessment, reassess(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.13
Nodes (13): MainWindow, test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_missing_context_unlocks_and_closes_branch(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation(), test_analysis_window(), test_clarification_wizard_shows_progress_and_reason() (+5 more)

### Community 37 - "EvaluationDialog"
Cohesion: 0.19
Nodes (3): EvaluationDialog, test_answer_without_numbers_recalculates_and_can_be_cleared(), test_details_clear_removes_text_fields()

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

### Community 57 - "main.py"
Cohesion: 0.16
Nodes (4): Skip, missing_questions(), Question, SelectionTests

### Community 60 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.12
Nodes (16): LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary(), make_book(), test_bad_row_rejected_before_writes() (+8 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 70 - ".run_solutions"
Cohesion: 0.17
Nodes (15): test_dialog_filters_then_restores_and_resets(), edit(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_conditional_recommendation_requires_answer(), test_domain_choice_updates_questions_and_clears_hidden_answers(), test_failed_solve_clears_stale_results(), test_manual_case_does_not_hide_recommendation() (+7 more)

### Community 72 - "pytest"
Cohesion: 0.30
Nodes (7): test_gui_fuzzy_threshold_survives_reopening(), test_gui_threshold_survives_reopening(), test_invalid_fuzzy_threshold_rejected(), test_invalid_threshold_rejected(), test_invalid_weights_are_rejected(), test_storage_is_validated_and_preserves_previous_values(), test_invalid_tokens()

### Community 77 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 79 - "test_db_errors.py"
Cohesion: 0.53
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 391 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `text.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.265) - this node is a cross-community bridge._
- **Are the 57 inferred relationships involving `MainWindow` (e.g. with `WorkflowResult` and `EvaluationDialog`) actually correct?**
  _`MainWindow` has 57 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._
- **Why does `14 декабря 2026 — анализ текста по §6–8` connect `text.py` to `Журнал работ`?**
  _High betweenness centrality (0.244) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `analyze()` (e.g. with `Construction` and `Bound`) actually correct?**
  _`analyze()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `matrix_review.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14518002322880372 - nodes in this community are weakly interconnected._