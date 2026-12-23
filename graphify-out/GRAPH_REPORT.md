# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~354,517 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 3003 nodes · 8870 edges · 151 communities (97 shown, 54 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 1670 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `98e3dc12`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- synthesis.py
- Журнал работ
- rank
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- seed_principles
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- test_local_ai_worker_search.py
- triz_context.py
- triz-dss
- QDialog
- Архитектурные решения
- ._ai_ui_active
- text.py
- ErrorMessage
- typing
- test_local_ai_providers.py
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- sqlalchemy
- field_validator
- LLMProvider
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- WorkerSession
- MainWindow
- triz_catalog.py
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
- rank
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1. Общие сведения
- 3. Архитектура приложения
- Domain
- LocalAITab
- Engine
- domain_repository.py
- test_local_ai_credentials.py
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- ._request_json
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- rule_editor.py
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- ._execute
- database.py
- triz_search.py
- apply_overrides
- AnalysisSession
- pytest
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- Any
- Any
- FakeBackend
- application/local_ai.py
- run_selection_stage
- reweight
- ApiChatRunner
- LlamaCliRunner
- AnalyzeRequest
- test_triz_reselection_pipeline.py
- test_triz_selection_filter.py
- ._render_results
- test_domains.py
- extract_json_object
- main.py
- triz_gui_worker.py
- test_field_cases.py
- TRIZ DSS
- triz_strategy.py
- ._ai_ui_active
- run_critique_stage
- merge_repeated_retrieval_pool
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- triz_api_runner.py
- test_local_ai_feasibility_ui.py
- _LiveSampler
- start.sh
- question_key
- make_result
- RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)
- json
- Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026
- domain/models.py
- GRAPHIFY.md
- Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026
- ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)
- PrincipleDialog
- test_local_ai_question_dedup.py
- FactCard
- json
- sys
- local_ai_worker_harness.py
- _stop_process
- ResourcesUnavailable

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 107 edges
3. `LocalAITab` - 99 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 66 edges
9. `seed_principles()` - 49 edges
10. `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` - 47 edges

## Surprising Connections (you probably didn't know these)
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py
- `1.1. Основные ограничения` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (151 total, 54 thin omitted)

### Community 0 - "synthesis.py"
Cohesion: 0.23
Nodes (11): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+3 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (83): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+75 more)

### Community 2 - "rank"
Cohesion: 0.18
Nodes (6): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), Факты, ограничения и рейтинг в GUI, 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, rank(), Rating, RankingTests

### Community 3 - "create_database_engine"
Cohesion: 0.13
Nodes (24): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), seed_classical_matrix(), Base, KnowledgeSource, MatrixCell (+16 more)

### Community 4 - "re"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.14
Nodes (13): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+5 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.16
Nodes (10): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true(), _win_snapshot_processes() (+2 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "seed_principles"
Cohesion: 0.08
Nodes (33): validate_text(), EvaluationDialog, load_expert_knowledge(), _refresh_metric(), seed_expert_knowledge(), Principle, ProductionRule, SolutionTemplate (+25 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.15
Nodes (13): Границы, Запуск, Запуск и параметры, Источники и проверка, Источники и проверка, Локальные выдержки-кандидаты (`tools/triz_context.py`), Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI, Модели (+5 more)

### Community 10 - "analyze"
Cohesion: 0.13
Nodes (16): Constraint, analyze(), _known_objects(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+8 more)

### Community 11 - "test_local_ai_worker_search.py"
Cohesion: 0.23
Nodes (6): _rag_python(), _require_real_search_env(), test_prepare_error_is_reported_via_pipeline_and_cancel(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical(), test_real_subprocess_hybrid_reaches_selection_with_open_stdin()

### Community 14 - "triz_context.py"
Cohesion: 0.21
Nodes (18): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+10 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "Архитектурные решения"
Cohesion: 0.06
Nodes (30): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+22 more)

### Community 22 - "text.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.07
Nodes (43): ErrorMessage, ResultMessage, AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed() (+35 more)

### Community 24 - "typing"
Cohesion: 0.13
Nodes (15): ConstraintStatus, RuleRepository, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+7 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.07
Nodes (31): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data() (+23 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.12
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 31 - "LLMProvider"
Cohesion: 0.21
Nodes (4): LLMProvider, RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.26
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.08
Nodes (32): MainWindow, test_effects_from_knowledge_tab(), test_answer_without_numbers_recalculates_and_can_be_cleared(), test_dialog_filters_then_restores_and_resets(), edit(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores() (+24 more)

### Community 37 - "triz_catalog.py"
Cohesion: 0.17
Nodes (21): test_selection_prompt_prioritizes_blocking_unknowns_questions(), _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), _clean() (+13 more)

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.40
Nodes (5): graphify, Границы продукта, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.20
Nodes (10): В каком порядке показаны варианты, Как ответы превращаются в баллы, Как уточнить решение, Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Предварительные оценки всех 421 решений, Пример с охлаждением процессора (+2 more)

### Community 40 - "Происхождение данных матрицы"
Cohesion: 0.40
Nodes (5): Дополнительная сверка 19.12.2026, Происхождение данных матрицы, Сверка 63 ячеек по четырём публикациям, Сверка всей сетки 39 × 39, Сверка с TRIZ Akademie, 11 декабря 2026 года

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

### Community 49 - "rank"
Cohesion: 0.24
Nodes (10): compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 57 - "Domain"
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 58 - "LocalAITab"
Cohesion: 0.07
Nodes (4): _clear_layout(), LocalAITab, _plain_label(), _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (17): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result(), test_cloud_gui_warning_masked_key_check_and_start() (+9 more)

### Community 61 - "test_local_ai_credentials.py"
Cohesion: 0.18
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.07
Nodes (17): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+9 more)

### Community 65 - "FactCard"
Cohesion: 0.09
Nodes (22): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_dedup_and_block(), test_explicit_equivalence_and_general_text() (+14 more)

### Community 66 - "._request_json"
Cohesion: 0.12
Nodes (4): clean_prompt(), _http_error_message(), _network_error_message(), _TruncatedResponse

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (22): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+14 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "rule_editor.py"
Cohesion: 0.13
Nodes (10): applicable_questions(), delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), workbook_scenario_questions(), evidence(), priority() (+2 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.08
Nodes (35): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt() (+27 more)

### Community 74 - "._execute"
Cohesion: 0.23
Nodes (8): cards_by_id(), has_user_answers(), _tokens_suffix(), analysis_stage(), build_effective_task(), retrieval_stage(), selection_stage(), permission_question()

### Community 75 - "database.py"
Cohesion: 0.09
Nodes (17): _isolate_credentials(), cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption() (+9 more)

### Community 76 - "triz_search.py"
Cohesion: 0.11
Nodes (23): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, build_default_embedder(), card_embedding_text(), content_hash(), _dot(), E5OnnxEmbedder, _enrich_results(), _format_result_line() (+15 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.11
Nodes (23): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+15 more)

### Community 79 - "pytest"
Cohesion: 0.06
Nodes (45): create_database_engine(), data_directory(), migrate(), seed_domains(), create_rule(), initialize_knowledge(), main(), RuleDialog (+37 more)

### Community 80 - "run_pipeline"
Cohesion: 0.09
Nodes (19): Файлы и архитектура, build_analysis_prompt(), isolated_env(), LlamaCliRunner, LLMError, main(), PipelineCancelled, PipelineError (+11 more)

### Community 81 - "feasibility.py"
Cohesion: 0.06
Nodes (80): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+72 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.09
Nodes (16): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CancelledMessage, CancelRequest, ClarificationMessage, LocalAIStartError, ProgressMessage, LocalAIWorkerProcess, _missing_key_message() (+8 more)

### Community 85 - "Any"
Cohesion: 0.15
Nodes (25): _build_feasibility_contexts(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), _compact_application_ref(), _extract_raw_item(), find_forbidden_keys(), _idea_text_field() (+17 more)

### Community 86 - "FakeBackend"
Cohesion: 0.14
Nodes (18): FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history() (+10 more)

### Community 87 - "application/local_ai.py"
Cohesion: 0.09
Nodes (24): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, build_answer_summary(), build_method_ratings(), ConstraintStatus, determine_winner(), evaluate_recommendation(), explain_audit_refs() (+16 more)

### Community 88 - "run_selection_stage"
Cohesion: 0.11
Nodes (23): Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов (+15 more)

### Community 89 - "reweight"
Cohesion: 0.14
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 90 - "ApiChatRunner"
Cohesion: 0.06
Nodes (24): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения (+16 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.09
Nodes (13): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+5 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.09
Nodes (16): AnalyzeRequest, AnswerGroup, AnswerItem, test_request_models_validate_answers_and_limits(), test_worker_default_runner_writes_only_to_unique_tmp(), test_worker_rejects_tmp_outside_root(), test_worker_session_cancel_while_waiting_answers_cleans_tmp(), test_worker_session_pause_answers_and_cleanup() (+8 more)

### Community 93 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 94 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 95 - "._render_results"
Cohesion: 0.22
Nodes (3): Дополнение (22.12.2026): метки и изоляция режимов, test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 96 - "test_domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "main.py"
Cohesion: 0.08
Nodes (15): Skip, apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold() (+7 more)

### Community 100 - "triz_gui_worker.py"
Cohesion: 0.14
Nodes (11): _Review, _Revision, catalog_extras(), _configure_stdio(), emit_model(), _limit_list(), main(), _message_id() (+3 more)

### Community 101 - "test_field_cases.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 103 - "triz_strategy.py"
Cohesion: 0.18
Nodes (9): test_matrix_verified_empty_and_unresolved_are_distinct(), test_no_guessing_outside_catalog(), test_permission_is_not_availability(), test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), shortlist() (+1 more)

### Community 106 - "._ai_ui_active"
Cohesion: 0.14
Nodes (3): boolean_box(), missing_questions(), Question

### Community 107 - "run_critique_stage"
Cohesion: 0.12
Nodes (21): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_application_payload(), parse_applications_partial() (+13 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 111 - "triz_api_runner.py"
Cohesion: 0.17
Nodes (4): _build_opener(), _clean_session_id(), _NoRedirectHandler, _validate_endpoint()

### Community 112 - "test_local_ai_feasibility_ui.py"
Cohesion: 0.42
Nodes (5): _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected()

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 117 - "make_result"
Cohesion: 0.09
Nodes (24): ClarificationMethod, make_analysis(), make_clarification(), make_methods(), make_result(), make_result_message(), test_contract_rejects_extra_fields_and_model_scores(), test_rating_unknown_is_none_not_zero_and_matches_rank() (+16 more)

### Community 119 - "RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)"
Cohesion: 0.22
Nodes (9): RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Аудит базы, Команды, Модель, эмбеддинги и кэш, Ограничения RAG-пилота, Проверки, Сравнение retrieval: lexical vs hybrid, Файлы и границы (+1 more)

### Community 120 - "json"
Cohesion: 0.07
Nodes (24): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+16 more)

### Community 126 - "Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026"
Cohesion: 0.22
Nodes (9): Датасет (`tools/triz_dataset.py`), Запуск и повтор, Итог и границы, Модель, Окружение, зависимости и GPU, Первый неудачный прогон и исправление памяти, Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026, Проверки и ограничения QLoRA (+1 more)

### Community 129 - "domain/models.py"
Cohesion: 0.19
Nodes (13): Rule, Truth, normalized_fact(), evaluate(), infer(), InferenceResult, invert(), leaves() (+5 more)

### Community 137 - "Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026"
Cohesion: 0.29
Nodes (7): Eval на всех 40 примерах до/после, Адаптер и отдельная проверка, Изменения инструмента, Параметры и обучение, Проверки и ограничения эксперимента, Условия запуска и проверка сплита, Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026

### Community 140 - "ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)"
Cohesion: 0.09
Nodes (24): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, AnalysisPayload, AnswersRequest, apply_task_edits(), ContinueRequest, ContractModel (+16 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 145 - "json"
Cohesion: 0.16
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 147 - "local_ai_worker_harness.py"
Cohesion: 0.13
Nodes (8): FakeProcedureRunner, _fake_default_runner(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 929 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `rank`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `Архитектурные решения`, `._ai_ui_active`, `DEVELOPMENT_PLAN.md`, `WorkerSession`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `triz_search.py`, `AnalysisSession`, `feasibility.py`, `LocalAIWorkerProcess`, `application/local_ai.py`, `run_selection_stage`, `ApiChatRunner`, `LlamaCliRunner`, `extract_json_object`, `run_critique_stage`?**
  _High betweenness centrality (0.087) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.024096385542168676 - nodes in this community are weakly interconnected._
- **Why does `rank()` connect `rank` to `DEVELOPMENT_PLAN.md`, `domain/models.py`, `FactCard`, `Инструкции для работы над TRIZ DSS`, `TRIZ DSS`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `19. Пользовательский интерфейс`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `run_pipeline`, `rank`, `1. Общие сведения`, `make_result`, `application/local_ai.py`, `FakeBackend`, `ApiChatRunner`, `Техническое задание на разработку TRIZ DSS`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.12897959183673469 - nodes in this community are weakly interconnected._