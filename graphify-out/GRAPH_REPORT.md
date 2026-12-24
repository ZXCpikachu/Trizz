# Graph Report - Trizz  (2026-12-24)

## Corpus Check
- 243 files · ~877,467 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: .ttl 5, (none) 1, .cmd 1)

## Summary
- 3735 nodes · 11392 edges · 170 communities (129 shown, 41 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 1913 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1761cb87`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ._execute
- Журнал работ
- test_local_ai_selection_recovery.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- main.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- test_local_ai_alternatives.py
- test_xlsx_dictionary.py
- test_knowledge_system.py
- knowledge_catalog.py
- triz_dss/__init__.py
- triz-dss
- QDialog
- LLMProvider
- apply_overrides
- text.py
- ErrorMessage
- typing
- test_local_ai_providers.py
- test_local_ai_worker_search.py
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- sqlalchemy
- field_validator
- RuntimeStatus
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- infrastructure/local_ai.py
- .__init__
- pytest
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
- workflow.py
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1. Общие сведения
- 3. Архитектура приложения
- Архитектурные решения
- ._update_controls
- Engine
- domain_repository.py
- ClarificationMessage
- QuestionFilterRunner
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- Any
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- MainWindow
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- application/local_ai.py
- .__init__
- database.py
- json
- apply_overrides
- analyze
- SolutionTemplate
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- Event
- Event
- triz_pipeline.py
- FakeBackend
- ._ai_ui_active
- Path
- reweight
- ApiChatRunner
- LlamaCliRunner
- AnalyzeRequest
- RuntimeError
- standards.py
- knowledge_search.py
- triz_context.py
- application/__init__.py
- extract_json_object
- json
- classes
- argparse
- TRIZ DSS
- triz_strategy.py
- domains.py
- QWidget
- test_task_model_and_standards.py
- run_critique_stage
- run_selection_stage
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- MonkeyPatch
- triz_api_runner.py
- verify_matrix_supplement.py
- math
- start.sh
- fixture
- question_key
- rank
- MonkeyPatch
- assessment.py
- json
- ._process
- Engine
- QDialog
- model_validator
- str
- ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)
- BaseException
- Exception
- analyze
- Рассмотрение потенциальных дубликатов знаний (24.12.2026)
- Any
- seed_domains
- engineering_functions.py
- StageMeta
- Request
- GRAPHIFY.md
- Итоговый отчёт: модернизация TRIZ DSS (24.12.2026)
- HardwareReport
- knowledge_audit.py
- ui/local_ai.py
- knowledge_pack.py
- test_local_ai_question_dedup.py
- test_triz_reselection_pipeline.py
- FactCard
- test_triz_selection_filter.py
- test_hardware.py
- _run_worker
- clarification.py
- Any
- emit_model
- .evaluate_solution
- LocalAIRuntime
- main
- compact_task_state
- conftest.py
- audit_workbook_duplicates.py
- merge_repeated_retrieval_pool

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 175 edges
2. `LocalAITab` - 138 edges
3. `Журнал работ` - 120 edges
4. `LLMProvider` - 90 edges
5. `analyze()` - 81 edges
6. `create_database_engine()` - 75 edges
7. `solve()` - 71 edges
8. `migrate()` - 70 edges
9. `LocalAIWorkerProcess` - 69 edges
10. `ErrorMessage` - 60 edges

## Surprising Connections (you probably didn't know these)
- `Текущий результат дедупликации (после чистки метаданных функций)` --references--> `find_duplicates()`  [INFERRED]
  docs/DEDUP_REVIEW.md → src/triz_dss/infrastructure/knowledge_dedup.py
- `23.12.2026 — Уточнения по задаче: карточки по методам вместо сплошного списка` --references--> `test_clarification_questions_are_grouped_into_readable_cards()`  [INFERRED]
  docs/PROGRESS.md → tests/test_ui_redesign.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (170 total, 41 thin omitted)

### Community 0 - "._execute"
Cohesion: 0.11
Nodes (21): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, cards_by_id(), has_user_answers(), _tokens_suffix(), analysis_stage(), retrieval_stage(), selection_stage() (+13 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (91): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+83 more)

### Community 2 - "test_local_ai_selection_recovery.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 3 - "create_database_engine"
Cohesion: 0.14
Nodes (26): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+18 more)

### Community 4 - "re"
Cohesion: 0.13
Nodes (14): _split_edit_list(), Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general() (+6 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.15
Nodes (14): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+6 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.09
Nodes (12): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+4 more)

### Community 7 - "matching.py"
Cohesion: 0.13
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "main.py"
Cohesion: 0.07
Nodes (11): Skip, EvaluationDialog, data_directory(), load_catalog(), main(), apply_theme(), test_catalog_release_and_attribution(), test_invalid_catalog() (+3 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.12
Nodes (16): Границы, Единый слой знаний для RAG и датасета (23.12.2026), Запуск, Запуск и параметры, Источники и проверка, Источники и проверка, Локальные выдержки-кандидаты (`tools/triz_context.py`), Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI (+8 more)

### Community 10 - "test_local_ai_alternatives.py"
Cohesion: 0.18
Nodes (8): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods(), test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order()

### Community 11 - "test_xlsx_dictionary.py"
Cohesion: 0.29
Nodes (7): field_engine(), run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions(), test_upgrade_variant_rules()

### Community 13 - "test_knowledge_system.py"
Cohesion: 0.15
Nodes (16): fts5_available(), restore_database(), _db_path(), _engine(), _load_dataset_module(), _package(), test_catalog_static_packs_and_db_overlay_reflect_user_changes(), test_collected_sources_manifest_and_reference_packs_are_honest() (+8 more)

### Community 14 - "knowledge_catalog.py"
Cohesion: 0.18
Nodes (23): _add_function_metadata(), _apply_db_overlay(), _apply_effect_enrichments(), _apply_principle_enrichments(), _as_text_list(), build_cards(), build_static_cards(), _build_static_cards_impl() (+15 more)

### Community 16 - "triz_dss/__init__.py"
Cohesion: 0.12
Nodes (23): _add_alias(), _add_link(), apply_package(), backup_database(), _base_cards(), _history(), ImportPreview, knowledge_statistics() (+15 more)

### Community 19 - "QDialog"
Cohesion: 0.12
Nodes (3): Background, _Job, _Signals

### Community 20 - "LLMProvider"
Cohesion: 0.09
Nodes (21): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), load_preferences(), Preferences, preferences_path() (+13 more)

### Community 21 - "apply_overrides"
Cohesion: 0.14
Nodes (15): AccelerationCapability, BackendContext, _cuda_artifacts_present(), _default_paths(), detect_hardware(), _detect_ram_mb(), _discover_project_root(), _driver_ok() (+7 more)

### Community 22 - "text.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.21
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 24 - "typing"
Cohesion: 0.11
Nodes (14): Rule, RuleRepository, Truth, Question, evaluate(), infer(), InferenceResult, invert() (+6 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.11
Nodes (29): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_cloud_retries_truncated_json_once() (+21 more)

### Community 26 - "test_local_ai_worker_search.py"
Cohesion: 0.11
Nodes (18): ADR-036. Формализованная модель задачи, маршрутизатор ТРИЗ, стандарты WUMM, уровни зрелости, поиск и управление контекстом (24.12.2026), 23 пункта отчёта, 24.12.2026 — Модернизация ядра ТРИЗ, знаний, поиска, контекста и отчёт, BudgetConfig, compact_knowledge_card(), ContextBudgetError, ContextDiagnostics, ContextManager (+10 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.15
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.05
Nodes (24): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+16 more)

### Community 30 - "field_validator"
Cohesion: 0.07
Nodes (4): _clean_str(), _clean_str_list(), MethodResult, ProgressMessage

### Community 31 - "RuntimeStatus"
Cohesion: 0.09
Nodes (5): 23.12.2026 — комплексная доработка UX/UI, аппаратного выбора режима и промптов, BackgroundTask, _Runnable, _Signals, KnowledgeManagerDialog

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 10. Модернизация 24.12.2026: знания, автономное ядро, поиск, контекст, UX и отчёт — ADR-036, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22 (+5 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "infrastructure/local_ai.py"
Cohesion: 0.06
Nodes (37): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Изменения по файлам, Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения (+29 more)

### Community 37 - "pytest"
Cohesion: 0.10
Nodes (24): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+16 more)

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

### Community 49 - "workflow.py"
Cohesion: 0.13
Nodes (20): Rating, clean(), context(), identity(), normalized(), render(), block(), fill() (+12 more)

### Community 57 - "Архитектурные решения"
Cohesion: 0.07
Nodes (27): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+19 more)

### Community 58 - "._update_controls"
Cohesion: 0.07
Nodes (6): _clear_layout(), LocalAITab, _task_card_lines(), test_task_change_cancels_resets_and_rejects_stale_result(), test_ai_result_summary_cards_table_and_technical_toggle(), test_clarification_questions_are_grouped_into_readable_cards()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (21): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LLMProvider, ProviderCheckMessage, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda() (+13 more)

### Community 61 - "ClarificationMessage"
Cohesion: 0.08
Nodes (28): 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, ClarificationMessage, ClarificationMethod, TaskCardMessage, make_analysis(), make_methods(), make_result(), make_result_message() (+20 more)

### Community 62 - "QuestionFilterRunner"
Cohesion: 0.25
Nodes (7): validate_catalog_references(), _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.13
Nodes (5): Catalog, Effect, Original, EffectsDialog, _filter()

### Community 65 - "FactCard"
Cohesion: 0.09
Nodes (24): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_dedup_and_block() (+16 more)

### Community 66 - "Any"
Cohesion: 0.11
Nodes (5): ApiChatRunner, clean_prompt(), _http_error_message(), _TruncatedResponse, LLMError

### Community 67 - "QWidget"
Cohesion: 0.11
Nodes (20): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+12 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "MainWindow"
Cohesion: 0.12
Nodes (6): Дополнение (22.12.2026): метки и изоляция режимов, MainWindow, test_unavailable_effects_do_not_break_window(), test_limits_priority_and_unknown(), test_threshold_reassesses_without_reanalysis(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.07
Nodes (33): test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered() (+25 more)

### Community 73 - "application/local_ai.py"
Cohesion: 0.11
Nodes (7): AnswerItem, RetrievalItem, RetrievalPayload, test_prioritize_shared_first_question_without_repeating_it(), test_format_answers_yes_no_and_skip_semantics(), _parse_error_detail(), _redact_secrets()

### Community 74 - ".__init__"
Cohesion: 0.12
Nodes (23): _as_text_list(), build_task_model(), _classify(), _clean(), _derived_goal(), extract_explicit_facts(), _extract_general_action_goal(), _extract_propositions() (+15 more)

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "json"
Cohesion: 0.14
Nodes (22): card_embedding_text(), content_hash(), _dot(), _enrich_results(), _format_result_line(), _index_meta(), _lexical_fingerprint(), lexical_ranking() (+14 more)

### Community 77 - "apply_overrides"
Cohesion: 0.07
Nodes (39): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+31 more)

### Community 78 - "analyze"
Cohesion: 0.11
Nodes (23): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+15 more)

### Community 79 - "SolutionTemplate"
Cohesion: 0.08
Nodes (35): normalized_fact(), validate_text(), load_expert_knowledge(), _refresh_metric(), Principle, ProductionRule, SolutionTemplate, applicable_questions() (+27 more)

### Community 80 - "run_pipeline"
Cohesion: 0.09
Nodes (23): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Файлы и архитектура, LocalAIResult, TokenCount, build_analysis_prompt(), isolated_env(), LlamaCliRunner (+15 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (91): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list() (+83 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.09
Nodes (12): LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), resolve_api_key(), _short(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans() (+4 more)

### Community 83 - "Event"
Cohesion: 0.18
Nodes (4): ClarificationState, ParameterRecord, test_clarification_state_limits_rounds_and_never_reasks_unknown_or_skipped(), test_one_answer_updates_multiple_facts_and_conflicts_are_not_confirmed()

### Community 84 - "Event"
Cohesion: 0.17
Nodes (17): CandidateSolution, _catalog_card_candidate(), _clean_list(), _confirmed_fact_values(), _conflicts_with_model(), describe_candidate(), DeterministicAnalysis, _fact_alignment() (+9 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.11
Nodes (38): ADR-031. Явно указывать в решении применяемые приёмы ТРИЗ (23.12.2026), 23.12.2026 — В карточке решения показываются применённые приёмы ТРИЗ, _build_feasibility_contexts(), build_selection_recovery_prompt(), _bullets(), _check_forbidden(), _clean_str(), _compact_application_ref() (+30 more)

### Community 86 - "FakeBackend"
Cohesion: 0.10
Nodes (21): AnswerGroup, RuntimeStatus, make_clarification(), test_result_ui_shows_honest_alternatives_status(), FakeBackend, _finish_with_answers(), _labels_text(), _set_spin() (+13 more)

### Community 88 - "Path"
Cohesion: 0.26
Nodes (9): _report(), test_ai_settings_are_grouped_and_show_hardware_warning(), test_configured_cloud_is_used_when_user_already_selected_it(), test_embedded_result_hides_status_strip_and_progress(), test_hardware_report_selects_default_mode_without_silent_cloud(), test_main_window_has_no_top_banner(), test_main_window_sidebar_toggle_and_settings_groups(), test_saved_choice_is_preserved_and_warned() (+1 more)

### Community 89 - "reweight"
Cohesion: 0.16
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 90 - "ApiChatRunner"
Cohesion: 0.19
Nodes (19): _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), _clean(), _effect_text() (+11 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.11
Nodes (11): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), format_overflow_message(), overflow_error_for(), parse_token_count() (+3 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.09
Nodes (20): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, AnalyzeRequest, task_digest(), FakeProcedureRunner, _fake_default_runner(), test_contract_rejects_extra_fields_and_model_scores(), test_request_models_validate_answers_and_limits(), test_validate_catalog_references_uses_catalog_only() (+12 more)

### Community 93 - "RuntimeError"
Cohesion: 0.17
Nodes (18): add(), _all_name_variants(), _as_list(), choose_canonical(), key(), content_hash(), _core_payload(), DedupReport (+10 more)

### Community 94 - "standards.py"
Cohesion: 0.15
Nodes (12): _examples(), _labels(), load_standards_structure(), _parent_for(), select_for_problem(), select_standards(), _situation_rank(), situations_from_problem() (+4 more)

### Community 95 - "knowledge_search.py"
Cohesion: 0.17
Nodes (13): _build_index(), _card_field_signature(), _card_field_tokens(), _catalog_fingerprint(), _CatalogIndex, clear_search_caches(), _fts5_ids(), _index_for_cards() (+5 more)

### Community 96 - "triz_context.py"
Cohesion: 0.22
Nodes (18): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+10 more)

### Community 97 - "application/__init__.py"
Cohesion: 0.22
Nodes (8): choose_default_mode(), cloud_provider_configured(), ModeDecision, HardwareStatus, _report(), test_mode_policy_cloud_requires_explicit_configured_provider(), test_mode_policy_prefers_local_only_when_cuda_ready(), test_mode_policy_preserves_explicit_user_choice_and_warns()

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "json"
Cohesion: 0.10
Nodes (25): create_database_engine(), migrate(), seed_expert_knowledge(), _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_draft_scores_are_fallbacks_for_unchanged_templates() (+17 more)

### Community 100 - "classes"
Cohesion: 0.10
Nodes (19): metadata_public, metadata_unconfirmed, noncommercial, not_collected, personal_only, redistributable_cc0, redistributable_cc_by_4, unconfirmed (+11 more)

### Community 101 - "argparse"
Cohesion: 0.21
Nodes (7): license_policy_summary(), load_manifest(), source_summary(), SourceArchiveError, sources_directory(), verify_manifest(), main()

### Community 102 - "TRIZ DSS"
Cohesion: 0.25
Nodes (8): TRIZ DSS, Единый слой знаний (23–24.12.2026), ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Обновление интерфейса и выбора режима (23.12.2026), Справочник физических эффектов, Установка и запуск

### Community 103 - "triz_strategy.py"
Cohesion: 0.13
Nodes (8): test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), permission_question(), principle_text(), shortlist(), stems()

### Community 104 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 105 - "QWidget"
Cohesion: 0.27
Nodes (7): card_maturity(), catalog_statistics(), _clean_list(), Maturity, maturity_summary(), missing_for_maturity(), _record()

### Community 106 - "test_task_model_and_standards.py"
Cohesion: 0.15
Nodes (5): classification_labels(), summarize_task_model(), _model(), test_pipe_example_formalized_without_hallucinating_contradiction(), test_task_model_distinguishes_known_facts_and_explicit_contradictions()

### Community 107 - "run_critique_stage"
Cohesion: 0.11
Nodes (21): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_critique_payload(), parse_critiques_partial() (+13 more)

### Community 108 - "run_selection_stage"
Cohesion: 0.11
Nodes (21): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Факты, ограничения и рейтинг в GUI, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи (+13 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "MonkeyPatch"
Cohesion: 0.15
Nodes (5): test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 111 - "triz_api_runner.py"
Cohesion: 0.10
Nodes (8): ADR-033. Ограниченный повтор сетевых сбоев облачного API (23.12.2026), 23.12.2026 — Сеть/TLS на стадии application в OpenCode Go, _build_opener(), _clean_session_id(), _is_transient_network_error(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 112 - "verify_matrix_supplement.py"
Cohesion: 0.31
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 113 - "math"
Cohesion: 0.19
Nodes (8): _default_counter(), build_deterministic_analysis(), evaluate_task(), evaluate_tasks(), _ndcg_at_k(), test_general_task_model_routes_new_domain_and_contradiction_tasks(), test_independent_eval_metrics_are_reproducible_and_honest(), main()

### Community 115 - "fixture"
Cohesion: 0.17
Nodes (12): Аудит и модернизация базы знаний TRIZ DSS (23.12.2026), Внешние источники (проверка 23.12.2026; решения пересмотрены 24.12.2026), Дополнение 24.12.2026 — данные из ранее отклонённых источников (ADR-035), Дополнение 24.12.2026 — модернизация знаний и поиска (ADR-036), Дубликаты и пересечения, Качество и ограничения, Методика, Ограничения (+4 more)

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 117 - "rank"
Cohesion: 0.14
Nodes (4): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, WorkerSession, order()

### Community 118 - "MonkeyPatch"
Cohesion: 0.20
Nodes (3): FakeResponse, test_runner_retries_transient_network_error_then_succeeds(), outcome()

### Community 119 - "assessment.py"
Cohesion: 0.16
Nodes (16): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+8 more)

### Community 120 - "json"
Cohesion: 0.07
Nodes (24): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+16 more)

### Community 122 - "Engine"
Cohesion: 0.22
Nodes (9): RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Аудит базы, Команды, Модель, эмбеддинги и кэш, Ограничения RAG-пилота, Проверки, Сравнение retrieval: lexical vs hybrid, Файлы и границы (+1 more)

### Community 123 - "QDialog"
Cohesion: 0.22
Nodes (9): Датасет (`tools/triz_dataset.py`), Запуск и повтор, Итог и границы, Модель, Окружение, зависимости и GPU, Первый неудачный прогон и исправление памяти, Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026, Проверки и ограничения QLoRA (+1 more)

### Community 126 - "ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)"
Cohesion: 0.25
Nodes (4): ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026), AccelerationBackend, register_acceleration_backend(), build_stylesheet()

### Community 127 - "BaseException"
Cohesion: 0.29
Nodes (7): Eval на всех 40 примерах до/после, Адаптер и отдельная проверка, Изменения инструмента, Параметры и обучение, Проверки и ограничения эксперимента, Условия запуска и проверка сплита, Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026

### Community 128 - "Exception"
Cohesion: 0.29
Nodes (6): 23.12.2026 — замер промптов после оптимизации, 24.12.2026 — замеры после сбора ранее отклонённых источников, 24.12.2026 — итоговые замеры после модернизации, Время анализа серверной задачи, Контекст и промпты, estimate_tokens_conservative()

### Community 129 - "analyze"
Cohesion: 0.12
Nodes (17): Constraint, analyze(), _known_objects(), test_custom_construction_detects_potential_conflict(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences() (+9 more)

### Community 130 - "Рассмотрение потенциальных дубликатов знаний (24.12.2026)"
Cohesion: 0.33
Nodes (6): Все рассмотренные пары, Итог, Приложение: исходная выборка 226 пар и 2 пары после первого структурирования, Рассмотрение потенциальных дубликатов знаний (24.12.2026), Текущие 36 пар, Текущий результат дедупликации (после чистки метаданных функций)

### Community 131 - "Any"
Cohesion: 0.22
Nodes (3): _ids_from_prompt(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 132 - "seed_domains"
Cohesion: 0.19
Nodes (13): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+5 more)

### Community 133 - "engineering_functions.py"
Cohesion: 0.15
Nodes (15): _action_map(), _alias_index(), classify_text(), function_keys(), function_label(), function_labels(), function_search_text(), keys_for_actions() (+7 more)

### Community 134 - "StageMeta"
Cohesion: 0.14
Nodes (17): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, StageMeta, test_contract_stage_meta_per_item_limits_and_aggregates(), build_application_prompt() (+9 more)

### Community 138 - "HardwareReport"
Cohesion: 0.12
Nodes (3): hardware_lines(), HardwareReport, FakeBackend

### Community 139 - "knowledge_audit.py"
Cohesion: 0.18
Nodes (7): audit_eval_set(), audit_knowledge(), EvalSetError, load_independent_eval_tasks(), render_audit_markdown(), test_independent_eval_tasks_are_honest_and_audit_reports_scope(), main()

### Community 140 - "ui/local_ai.py"
Cohesion: 0.09
Nodes (12): build_answer_summary(), explain_audit_refs(), MethodRating, _bullets(), _collapsible_detail(), _detail_card(), _detail_tab(), _is_non_catalog_method() (+4 more)

### Community 141 - "knowledge_pack.py"
Cohesion: 0.27
Nodes (12): bundled_pack_directory(), _clean(), entry_content_hash(), load_bundled_packages(), load_package(), LoadedPackage, PackageError, _string_list() (+4 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.22
Nodes (7): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 143 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 145 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 146 - "test_hardware.py"
Cohesion: 0.33
Nodes (12): _project(), _result(), _runner(), run(), test_acceleration_backend_registry_is_extensible(), test_cuda_available_with_compatible_gpu_driver_vram_and_model(), test_gpu_without_cuda_build_is_not_considered_ready(), test_insufficient_vram_status() (+4 more)

### Community 147 - "_run_worker"
Cohesion: 0.21
Nodes (9): _app_item(), _contexts_from_prompt(), _prompt_ids(), _run_worker(), test_worker_audit_rejects_initial_then_targeted_alternative_passes_same_pipeline(), test_worker_audit_targeted_search_cancellation_and_error(), test_worker_audit_targeted_search_empty_keeps_partial_honest(), test_worker_audit_targeted_search_respects_max_methods() (+1 more)

### Community 148 - "clarification.py"
Cohesion: 0.33
Nodes (7): is_design_detail(), _norm(), _object_for_material(), _object_in_question(), parameter_key(), question_priority(), test_parameter_keys_deduplicate_paraphrases_but_not_different_objects()

### Community 149 - "Any"
Cohesion: 0.32
Nodes (5): catalog_extras(), _limit_list(), _merge_batch_metas(), _message_id(), _short()

### Community 152 - "LocalAIRuntime"
Cohesion: 0.25
Nodes (4): _cached_hardware_report(), clear_hardware_cache(), LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 153 - "main"
Cohesion: 0.25
Nodes (5): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_worker_failure_allows_retry()

## Knowledge Gaps
- **2 isolated node(s):** `triz-dss`, `PYTHONPATH`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1145 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LocalAITab` connect `._update_controls` to `StageMeta`, `main.py`, `HardwareReport`, `ui/local_ai.py`, `LLMProvider`, `text.py`, `ErrorMessage`, `field_validator`, `RuntimeStatus`, `infrastructure/local_ai.py`, `.__init__`, `Инструкции для работы над TRIZ DSS`, `domain_repository.py`, `ClarificationMessage`, `MainWindow`, `application/local_ai.py`, `run_pipeline`, `feasibility.py`, `LocalAIWorkerProcess`, `FakeBackend`, `._ai_ui_active`, `Path`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 87 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `LLMProvider`) actually correct?**
  _`MainWindow` has 87 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss`, `PYTHONPATH` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `._execute` be split into smaller, more focused modules?**
  _Cohesion score 0.10984848484848485 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `analyze`, `seed_domains`, `construction_dialog.py`, `main.py`, `HardwareReport`, `test_xlsx_dictionary.py`, `test_knowledge_system.py`, `QDialog`, `.evaluate_solution`, `RuntimeStatus`, `infrastructure/local_ai.py`, `.__init__`, `pytest`, `workflow.py`, `._update_controls`, `domain_repository.py`, `ClarificationMessage`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `SolutionTemplate`, `run_pipeline`, `Event`, `FakeBackend`, `._ai_ui_active`, `Path`, `json`, `json`, `._process`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 65 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 65 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02197802197802198 - nodes in this community are weakly interconnected._