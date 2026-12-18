# Graph Report - Trizz  (2026-12-18)

## Corpus Check
- 124 files · ~102,489 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 1069 nodes · 3079 edges · 66 communities (44 shown, 22 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 360 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b6121537`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_engine.py
- Журнал работ
- seed.py
- create_database_engine
- re
- construction_dialog.py
- test_evaluation.py
- matching.py
- domain/models.py
- verify_matrix_supplement.py
- analyze
- workflow.py
- domains.py
- triz-dss
- MainWindow
- PrincipleDialog
- solve
- workbook_lexicon.py
- synthesis.py
- main.py
- text.py
- pytest
- Техническое задание на разработку TRIZ DSS
- evaluate
- sqlalchemy
- xlsx_dictionary.py
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- test_selection.py
- .run_solutions
- infrastructure/models.py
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
- EvaluationDialog
- domain_repository.py
- normalized_fact
- xlsx_scenarios.py
- TypedAnswer
- .enter_solution_measurement
- split_sentences
- test_gui_import_and_analysis

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 121 edges
2. `analyze()` - 71 edges
3. `solve()` - 68 edges
4. `create_database_engine()` - 66 edges
5. `migrate()` - 65 edges
6. `Журнал работ` - 55 edges
7. `seed_principles()` - 45 edges
8. `ProductionRule` - 32 edges
9. `SolutionTemplate` - 31 edges
10. `Principle` - 30 edges

## Surprising Connections (you probably didn't know these)
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `FactMeta`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `AnalysisSession`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py
- `test_physical_contradiction_is_shown_in_window()` --uses--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (66 total, 22 thin omitted)

### Community 0 - "test_engine.py"
Cohesion: 0.24
Nodes (3): missing_questions(), Question, SelectionTests

### Community 1 - "Журнал работ"
Cohesion: 0.04
Nodes (52): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+44 more)

### Community 2 - "seed.py"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 3 - "create_database_engine"
Cohesion: 0.05
Nodes (68): validate_text(), create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), Principle (+60 more)

### Community 4 - "re"
Cohesion: 0.11
Nodes (17): Contradiction, _compiled(), Construction, detect_custom(), validate_construction(), _append_unique(), detect_causal(), detect_general() (+9 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.23
Nodes (9): ConstructionDialog, create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction(), LanguageConstruction (+1 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.10
Nodes (24): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+16 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "domain/models.py"
Cohesion: 0.16
Nodes (13): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+5 more)

### Community 9 - "verify_matrix_supplement.py"
Cohesion: 0.17
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 10 - "analyze"
Cohesion: 0.15
Nodes (15): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+7 more)

### Community 11 - "workflow.py"
Cohesion: 0.18
Nodes (12): rank(), Rating, compatible_pairs(), Recommendation, reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 14 - "domains.py"
Cohesion: 0.16
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "MainWindow"
Cohesion: 0.16
Nodes (3): MainWindow, test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 21 - "solve"
Cohesion: 0.13
Nodes (19): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits(), test_render_and_replay(), test_explanation_includes_known_context_and_actual_matrix_evidence() (+11 more)

### Community 22 - "workbook_lexicon.py"
Cohesion: 0.11
Nodes (12): _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed() (+4 more)

### Community 23 - "synthesis.py"
Cohesion: 0.29
Nodes (8): clean(), context(), identity(), normalized(), render(), block(), fill(), merge_text()

### Community 25 - "text.py"
Cohesion: 0.13
Nodes (21): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _extract_change(), _extract_characteristics() (+13 more)

### Community 26 - "pytest"
Cohesion: 0.09
Nodes (23): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+15 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "evaluate"
Cohesion: 0.13
Nodes (16): Rule, RuleRepository, evaluate(), infer(), InferenceResult, invert(), leaves(), Template (+8 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

### Community 30 - "xlsx_dictionary.py"
Cohesion: 0.11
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
Cohesion: 0.20
Nodes (10): assess_principles(), PrincipleAssessment, reassess(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 36 - ".run_solutions"
Cohesion: 0.11
Nodes (25): test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_missing_context_unlocks_and_closes_branch(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers() (+17 more)

### Community 37 - "infrastructure/models.py"
Cohesion: 0.12
Nodes (6): Base, PrincipleReference, seed_principle_references(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database()

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.40
Nodes (5): graphify, Границы продукта, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.33
Nodes (6): Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Пример с охлаждением процессора, Проверка ограничений, Распознанные сведения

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
Cohesion: 0.40
Nodes (4): Настройка шаблона, От задачи к варианту, Повторы и совместимость, Формирование решений по § 13

### Community 47 - "Импорт словаря Excel"
Cohesion: 0.40
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "10. База знаний ТРИЗ"
Cohesion: 0.67
Nodes (3): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ

### Community 57 - "EvaluationDialog"
Cohesion: 0.20
Nodes (4): EvaluationDialog, test_details_clear_removes_text_fields(), test_dialog_filters_then_restores_and_resets(), edit()

### Community 58 - "domain_repository.py"
Cohesion: 0.20
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 60 - "normalized_fact"
Cohesion: 0.21
Nodes (4): normalized_fact(), workbook_scenario_questions(), evidence(), priority()

### Community 61 - "xlsx_scenarios.py"
Cohesion: 0.27
Nodes (5): _rows(), parse_scenarios(), indexed(), _verify(), _yes()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 363 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `text.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.204) - this node is a cross-community bridge._
- **Are the 67 inferred relationships involving `MainWindow` (e.g. with `Skip` and `TypedAnswer`) actually correct?**
  _`MainWindow` has 67 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.038461538461538464 - nodes in this community are weakly interconnected._
- **Why does `14 декабря 2026 — анализ текста по §6–8` connect `text.py` to `Журнал работ`?**
  _High betweenness centrality (0.191) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `analyze()` (e.g. with `Construction` and `Bound`) actually correct?**
  _`analyze()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `seed.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14518002322880372 - nodes in this community are weakly interconnected._