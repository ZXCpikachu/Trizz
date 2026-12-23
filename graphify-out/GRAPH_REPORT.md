# Graph Report - Trizz-main  (2026-12-24)

## Corpus Check
- 243 files · ~877,114 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: .ttl 5, (none) 1, .cmd 1)

## Summary
- 3710 nodes · 11417 edges · 141 communities (117 shown, 24 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 1923 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `38fa973c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- triz_pipeline.py
- Журнал работ
- test_local_ai_selection_recovery.py
- seed.py
- constructions.py
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- EvaluationDialog
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- test_local_ai_alternatives.py
- initialize_knowledge
- json
- knowledge_catalog.py
- knowledge_import.py
- triz-dss
- Background
- LLMProvider
- hardware.py
- test_triz_application_batches.py
- test_local_ai_reselection.py
- dataclasses
- test_local_ai_providers.py
- context_manager.py
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- main.py
- field_validator
- collections_abc
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- triz_gui_worker.py
- MainWindow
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
- WorkflowResult
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1.1. Основные ограничения
- 3. Архитектура приложения
- Архитектурные решения
- LocalAITab
- test_triz_context_budget.py
- test_local_ai_cloud_infra_gui.py
- os
- test_local_ai_question_filter.py
- test_effects.py
- answer_widget.py
- solve
- ApiChatRunner
- measurements.py
- Альтернативные решения для 200 сценариев
- triz_train.ps1
- workflow.py
- triz_train.py
- .run_analysis
- pathlib
- re
- test_triz_rag.py
- triz_search.py
- test_triz_dataset.py
- analyze
- create_database_engine
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- ClarificationState
- deterministic_solver.py
- Any
- make_result
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- test_ui_redesign.py
- test_selection.py
- triz_catalog.py
- triz_context_budget.py
- AnalyzeRequest
- knowledge_dedup.py
- standards.py
- knowledge_search.py
- triz_context.py
- HardwareReport
- _run_batched_stage
- test_db_errors.py
- classes
- knowledge_sources.py
- TRIZ DSS
- triz_strategy.py
- domains.py
- knowledge_quality.py
- test_task_model_and_standards.py
- run_critique_stage
- ._execute
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- test_model_list_session_success_error_and_cancel
- triz_api_runner.py
- verify_matrix_supplement.py
- build_deterministic_analysis
- start.sh
- Аудит и модернизация базы знаний TRIZ DSS (23.12.2026)
- canonical_question_key
- WorkerSession
- FakeResponse
- Requirement
- xlsx_dictionary.py
- test_engine.py
- RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)
- Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026
- RuleDialog
- E5OnnxEmbedder
- ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)
- Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026
- estimate_tokens_conservative
- test_triz_strategy.py
- Рассмотрение потенциальных дубликатов знаний (24.12.2026)
- YesNoRunner
- data
- SortableNumberItem
- 0007_server_goal.py
- Приёмка и доказательства
- GRAPHIFY.md
- Итоговый отчёт: модернизация TRIZ DSS (24.12.2026)
- application/local_ai.py
- ResultMessage
- FactCard

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 191 edges
2. `LocalAITab` - 141 edges
3. `Журнал работ` - 119 edges
4. `LLMProvider` - 90 edges
5. `analyze()` - 81 edges
6. `create_database_engine()` - 75 edges
7. `solve()` - 71 edges
8. `migrate()` - 70 edges
9. `LocalAIWorkerProcess` - 69 edges
10. `ErrorMessage` - 60 edges

## Surprising Connections (you probably didn't know these)
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py
- `1.1. Основные ограничения` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py
- `27. Критерии приёмки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (141 total, 24 thin omitted)

### Community 0 - "triz_pipeline.py"
Cohesion: 0.10
Nodes (31): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Дополнение (22.12.2026): пакетные application/critique и частичный успех, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values(), build_analysis_prompt(), build_application_prompt(), build_application_retry_prompt() (+23 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (89): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+81 more)

### Community 2 - "test_local_ai_selection_recovery.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 3 - "seed.py"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "constructions.py"
Cohesion: 0.13
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.15
Nodes (13): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+5 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.05
Nodes (23): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry(), _linux_snapshot_processes(), _linux_working_set_bytes() (+15 more)

### Community 7 - "matching.py"
Cohesion: 0.13
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "EvaluationDialog"
Cohesion: 0.12
Nodes (7): EvaluationDialog, TemplateDialog, test_answer_without_numbers_recalculates_and_can_be_cleared(), test_details_clear_removes_text_fields(), test_dialog_filters_then_restores_and_resets(), test_expert_persistence_and_session_priority(), edit()

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.12
Nodes (16): Границы, Единый слой знаний для RAG и датасета (23.12.2026), Запуск, Запуск и параметры, Источники и проверка, Источники и проверка, Локальные выдержки-кандидаты (`tools/triz_context.py`), Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI (+8 more)

### Community 10 - "test_local_ai_alternatives.py"
Cohesion: 0.18
Nodes (8): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods(), test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order()

### Community 11 - "initialize_knowledge"
Cohesion: 0.14
Nodes (10): _calculate(), initialize_knowledge(), main(), field_engine(), run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust() (+2 more)

### Community 13 - "json"
Cohesion: 0.10
Nodes (22): audit_eval_set(), audit_knowledge(), EvalSetError, load_independent_eval_tasks(), render_audit_markdown(), _db_path(), _engine(), _load_dataset_module() (+14 more)

### Community 14 - "knowledge_catalog.py"
Cohesion: 0.07
Nodes (50): _action_map(), _alias_index(), classify_text(), function_keys(), function_label(), function_labels(), function_search_text(), keys_for_actions() (+42 more)

### Community 16 - "knowledge_import.py"
Cohesion: 0.11
Nodes (27): _add_alias(), _add_link(), apply_package(), backup_database(), _base_cards(), _history(), ImportPreview, knowledge_statistics() (+19 more)

### Community 19 - "Background"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "LLMProvider"
Cohesion: 0.14
Nodes (11): LLMProvider, _all_provider_value(), CredentialStore, _provider_value(), FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format() (+3 more)

### Community 21 - "hardware.py"
Cohesion: 0.10
Nodes (29): AccelerationCapability, BackendContext, _cuda_artifacts_present(), _default_paths(), detect_hardware(), _detect_ram_mb(), _discover_project_root(), _driver_ok() (+21 more)

### Community 22 - "test_triz_application_batches.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "test_local_ai_reselection.py"
Cohesion: 0.23
Nodes (12): _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow(), test_worker_repeated_open_question_filtered_without_retry_or_fallback(), test_worker_repeated_selection_api_error_is_not_replaced_by_fallback() (+4 more)

### Community 24 - "dataclasses"
Cohesion: 0.13
Nodes (14): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+6 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.12
Nodes (28): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_cloud_retries_truncated_json_once() (+20 more)

### Community 26 - "context_manager.py"
Cohesion: 0.09
Nodes (21): ADR-036. Формализованная модель задачи, маршрутизатор ТРИЗ, стандарты WUMM, уровни зрелости, поиск и управление контекстом (24.12.2026), 23 пункта отчёта, 24.12.2026 — Модернизация ядра ТРИЗ, знаний, поиска, контекста и отчёт, BudgetConfig, compact_knowledge_card(), compact_task_state(), ContextBudgetError, ContextDiagnostics (+13 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.14
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 29 - "main.py"
Cohesion: 0.05
Nodes (17): validate_text(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), Principle (+9 more)

### Community 31 - "collections_abc"
Cohesion: 0.08
Nodes (6): 23.12.2026 — комплексная доработка UX/UI, аппаратного выбора режима и промптов, apply_theme(), BackgroundTask, _Runnable, _Signals, KnowledgeManagerDialog

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 10. Модернизация 24.12.2026: знания, автономное ядро, поиск, контекст, UX и отчёт — ADR-036, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22 (+5 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "triz_gui_worker.py"
Cohesion: 0.05
Nodes (35): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, CancelledMessage (+27 more)

### Community 36 - "MainWindow"
Cohesion: 0.06
Nodes (6): 23.12.2026 — Убран верхний баннер и служебная плашка статуса в итоговом ответе, MainWindow, NoticeLabel, test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 37 - "pytest"
Cohesion: 0.05
Nodes (44): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+36 more)

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.50
Nodes (4): graphify, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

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

### Community 49 - "WorkflowResult"
Cohesion: 0.24
Nodes (10): compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 57 - "Архитектурные решения"
Cohesion: 0.07
Nodes (28): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+20 more)

### Community 58 - "LocalAITab"
Cohesion: 0.05
Nodes (13): Границы продукта, MethodRating, _bullets(), _clear_layout(), _collapsible_detail(), _detail_card(), _detail_tab(), _is_non_catalog_method() (+5 more)

### Community 59 - "test_triz_context_budget.py"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "test_local_ai_cloud_infra_gui.py"
Cohesion: 0.14
Nodes (17): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result(), test_cloud_gui_warning_masked_key_check_and_start() (+9 more)

### Community 61 - "os"
Cohesion: 0.20
Nodes (11): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, credentials_path(), load_preferences(), Preferences, preferences_path(), save_analysis_mode(), save_local_cpu_mode(), save_preferences() (+3 more)

### Community 62 - "test_local_ai_question_filter.py"
Cohesion: 0.27
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 63 - "test_effects.py"
Cohesion: 0.09
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 64 - "answer_widget.py"
Cohesion: 0.18
Nodes (3): boolean_box(), Skip, TypedAnswer

### Community 65 - "solve"
Cohesion: 0.10
Nodes (24): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_dedup_and_block() (+16 more)

### Community 66 - "ApiChatRunner"
Cohesion: 0.13
Nodes (4): ApiChatRunner, clean_prompt(), _http_error_message(), _TruncatedResponse

### Community 67 - "measurements.py"
Cohesion: 0.11
Nodes (21): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+13 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "triz_train.ps1"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "workflow.py"
Cohesion: 0.14
Nodes (18): Rule, RuleRepository, normalized_fact(), clean(), context(), identity(), normalized(), render() (+10 more)

### Community 71 - "triz_train.py"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - ".run_analysis"
Cohesion: 0.09
Nodes (30): test_effects_from_knowledge_tab(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered(), test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation() (+22 more)

### Community 73 - "pathlib"
Cohesion: 0.06
Nodes (9): data_directory(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), old_conditions() (+1 more)

### Community 74 - "re"
Cohesion: 0.15
Nodes (21): _as_text_list(), build_task_model(), _classify(), _clean(), _derived_goal(), extract_explicit_facts(), _extract_general_action_goal(), _extract_propositions() (+13 more)

### Community 75 - "test_triz_rag.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.14
Nodes (23): cards_by_id(), card_embedding_text(), content_hash(), _dot(), _enrich_results(), _format_result_line(), _index_meta(), _lexical_fingerprint() (+15 more)

### Community 77 - "test_triz_dataset.py"
Cohesion: 0.07
Nodes (39): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+31 more)

### Community 78 - "analyze"
Cohesion: 0.07
Nodes (39): 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, analyze(), _clause_start(), _engineering_context(), _extract_change() (+31 more)

### Community 79 - "create_database_engine"
Cohesion: 0.08
Nodes (63): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), _refresh_metric(), seed_expert_knowledge(), ProductionRule, SolutionTemplate (+55 more)

### Community 80 - "run_pipeline"
Cohesion: 0.09
Nodes (17): TokenCount, isolated_env(), LlamaCliRunner, main(), retrieve_cards(), run_alternatives_recovery_stage(), run_analysis_stage(), _run_cancellable_process() (+9 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (86): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+78 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.05
Nodes (24): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CancelRequest, ClarificationMessage, ErrorMessage, LocalAIStartError, RuntimeStatus, _cached_hardware_report(), clear_hardware_cache() (+16 more)

### Community 83 - "ClarificationState"
Cohesion: 0.12
Nodes (11): ClarificationState, is_design_detail(), _norm(), _object_for_material(), _object_in_question(), parameter_key(), ParameterRecord, question_priority() (+3 more)

### Community 84 - "deterministic_solver.py"
Cohesion: 0.15
Nodes (17): CandidateSolution, _catalog_card_candidate(), _clean_list(), _confirmed_fact_values(), _conflicts_with_model(), describe_candidate(), DeterministicAnalysis, _fact_alignment() (+9 more)

### Community 85 - "Any"
Cohesion: 0.10
Nodes (32): ADR-031. Явно указывать в решении применяемые приёмы ТРИЗ (23.12.2026), Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 23.12.2026 — В карточке решения показываются применённые приёмы ТРИЗ, _build_feasibility_contexts(), build_idea_recovery_prompt(), build_local_critique_prompt(), build_selection_recovery_prompt() (+24 more)

### Community 86 - "make_result"
Cohesion: 0.10
Nodes (37): ClarificationMethod, LocalAIResult, make_analysis(), make_methods(), make_result(), test_result_ui_shows_honest_alternatives_status(), test_contract_rejects_extra_fields_and_model_scores(), FakeBackend (+29 more)

### Community 88 - "test_ui_redesign.py"
Cohesion: 0.14
Nodes (12): 23.12.2026 — Уточнения по задаче: карточки по методам вместо сплошного списка, FakeBackend, _report(), test_ai_settings_are_grouped_and_show_hardware_warning(), test_clarification_questions_are_grouped_into_readable_cards(), test_configured_cloud_is_used_when_user_already_selected_it(), test_embedded_result_hides_status_strip_and_progress(), test_hardware_report_selects_default_mode_without_silent_cloud() (+4 more)

### Community 89 - "test_selection.py"
Cohesion: 0.22
Nodes (10): assess_principles(), PrincipleAssessment, reassess(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 90 - "triz_catalog.py"
Cohesion: 0.19
Nodes (19): _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), _clean(), _effect_text() (+11 more)

### Community 91 - "triz_context_budget.py"
Cohesion: 0.12
Nodes (11): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), format_overflow_message(), overflow_error_for(), parse_token_count() (+3 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.04
Nodes (29): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Поведение и границы, Проверки и ограничения, Проверки облачного режима, Режим, ключ и проверка подключения (+21 more)

### Community 93 - "knowledge_dedup.py"
Cohesion: 0.17
Nodes (18): add(), _all_name_variants(), _as_list(), choose_canonical(), key(), content_hash(), _core_payload(), DedupReport (+10 more)

### Community 94 - "standards.py"
Cohesion: 0.15
Nodes (12): _examples(), _labels(), load_standards_structure(), _parent_for(), select_for_problem(), select_standards(), _situation_rank(), situations_from_problem() (+4 more)

### Community 95 - "knowledge_search.py"
Cohesion: 0.17
Nodes (14): _build_index(), _card_field_signature(), _card_field_tokens(), _catalog_fingerprint(), _CatalogIndex, clear_search_caches(), fts5_available(), _fts5_ids() (+6 more)

### Community 96 - "triz_context.py"
Cohesion: 0.22
Nodes (18): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+10 more)

### Community 97 - "HardwareReport"
Cohesion: 0.14
Nodes (8): choose_default_mode(), cloud_provider_configured(), ModeDecision, HardwareReport, _report(), test_mode_policy_cloud_requires_explicit_configured_provider(), test_mode_policy_prefers_local_only_when_cuda_ready(), test_mode_policy_preserves_explicit_user_choice_and_warns()

### Community 98 - "_run_batched_stage"
Cohesion: 0.15
Nodes (8): 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, _chunk_ids(), extract_json_object(), _extract_raw_item(), _run_batched_stage(), _stage_object(), _strip_trailing_commas()

### Community 99 - "test_db_errors.py"
Cohesion: 0.53
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

### Community 100 - "classes"
Cohesion: 0.10
Nodes (19): metadata_public, metadata_unconfirmed, noncommercial, not_collected, personal_only, redistributable_cc0, redistributable_cc_by_4, unconfirmed (+11 more)

### Community 101 - "knowledge_sources.py"
Cohesion: 0.22
Nodes (7): license_policy_summary(), load_manifest(), source_summary(), SourceArchiveError, sources_directory(), verify_manifest(), main()

### Community 102 - "TRIZ DSS"
Cohesion: 0.25
Nodes (8): TRIZ DSS, Единый слой знаний (23–24.12.2026), ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Обновление интерфейса и выбора режима (23.12.2026), Справочник физических эффектов, Установка и запуск

### Community 103 - "triz_strategy.py"
Cohesion: 0.21
Nodes (7): matches_purpose(), matrix_cell(), matrix_pair(), permission_question(), principle_text(), shortlist(), stems()

### Community 104 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 105 - "knowledge_quality.py"
Cohesion: 0.27
Nodes (7): card_maturity(), catalog_statistics(), _clean_list(), Maturity, maturity_summary(), missing_for_maturity(), _record()

### Community 106 - "test_task_model_and_standards.py"
Cohesion: 0.19
Nodes (7): classification_labels(), summarize_task_model(), _model(), test_pipe_example_formalized_without_hallucinating_contradiction(), test_router_selects_minimal_tool_for_each_situation(), ids(), test_task_model_distinguishes_known_facts_and_explicit_contradictions()

### Community 107 - "run_critique_stage"
Cohesion: 0.17
Nodes (19): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, _enrich_items(), _filter_applications(), _filter_selection(), normalize_application_payload(), normalize_critique_payload(), _normalize_single_item_payload(), parse_applications_partial() (+11 more)

### Community 108 - "._execute"
Cohesion: 0.09
Nodes (19): 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, has_user_answers(), _tokens_suffix(), analysis_stage(), retrieval_stage(), selection_stage() (+11 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "test_model_list_session_success_error_and_cancel"
Cohesion: 0.15
Nodes (5): test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 111 - "triz_api_runner.py"
Cohesion: 0.11
Nodes (8): ADR-033. Ограниченный повтор сетевых сбоев облачного API (23.12.2026), 23.12.2026 — Сеть/TLS на стадии application в OpenCode Go, _build_opener(), _clean_session_id(), _is_transient_network_error(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 112 - "verify_matrix_supplement.py"
Cohesion: 0.33
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 113 - "build_deterministic_analysis"
Cohesion: 0.24
Nodes (6): build_deterministic_analysis(), evaluate_task(), evaluate_tasks(), _ndcg_at_k(), test_general_task_model_routes_new_domain_and_contradiction_tasks(), test_independent_eval_metrics_are_reproducible_and_honest()

### Community 115 - "Аудит и модернизация базы знаний TRIZ DSS (23.12.2026)"
Cohesion: 0.17
Nodes (12): Аудит и модернизация базы знаний TRIZ DSS (23.12.2026), Внешние источники (проверка 23.12.2026; решения пересмотрены 24.12.2026), Дополнение 24.12.2026 — данные из ранее отклонённых источников (ADR-035), Дополнение 24.12.2026 — модернизация знаний и поиска (ADR-036), Дубликаты и пересечения, Качество и ограничения, Методика, Ограничения (+4 more)

### Community 116 - "canonical_question_key"
Cohesion: 0.19
Nodes (10): canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task(), test_question_equivalence_keeps_different_conditions_distinct() (+2 more)

### Community 117 - "WorkerSession"
Cohesion: 0.10
Nodes (7): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, TaskContextEdits, _fake_default_runner(), WorkerSession, order()

### Community 118 - "FakeResponse"
Cohesion: 0.20
Nodes (3): FakeResponse, slow(), outcome()

### Community 119 - "Requirement"
Cohesion: 0.31
Nodes (7): Requirement, risk_conflicts(), test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation(), test_optional_constraint_changes_rating_without_filtering(), test_risk_matching_respects_direction_and_unknown_status(), test_unknown_optional_constraint_does_not_claim_complete_score()

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.07
Nodes (25): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+17 more)

### Community 121 - "test_engine.py"
Cohesion: 0.24
Nodes (3): missing_questions(), Question, SelectionTests

### Community 122 - "RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)"
Cohesion: 0.22
Nodes (9): RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Аудит базы, Команды, Модель, эмбеддинги и кэш, Ограничения RAG-пилота, Проверки, Сравнение retrieval: lexical vs hybrid, Файлы и границы (+1 more)

### Community 123 - "Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026"
Cohesion: 0.22
Nodes (9): Датасет (`tools/triz_dataset.py`), Запуск и повтор, Итог и границы, Модель, Окружение, зависимости и GPU, Первый неудачный прогон и исправление памяти, Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026, Проверки и ограничения QLoRA (+1 more)

### Community 126 - "ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)"
Cohesion: 0.25
Nodes (4): ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026), AccelerationBackend, register_acceleration_backend(), build_stylesheet()

### Community 127 - "Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026"
Cohesion: 0.29
Nodes (7): Eval на всех 40 примерах до/после, Адаптер и отдельная проверка, Изменения инструмента, Параметры и обучение, Проверки и ограничения эксперимента, Условия запуска и проверка сплита, Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026

### Community 128 - "estimate_tokens_conservative"
Cohesion: 0.29
Nodes (6): 23.12.2026 — замер промптов после оптимизации, 24.12.2026 — замеры после сбора ранее отклонённых источников, 24.12.2026 — итоговые замеры после модернизации, Время анализа серверной задачи, Контекст и промпты, estimate_tokens_conservative()

### Community 130 - "Рассмотрение потенциальных дубликатов знаний (24.12.2026)"
Cohesion: 0.33
Nodes (6): Все рассмотренные пары, Итог, Приложение: исходная выборка 226 пар и 2 пары после первого структурирования, Рассмотрение потенциальных дубликатов знаний (24.12.2026), Текущие 36 пар, Текущий результат дедупликации (после чистки метаданных функций)

### Community 132 - "data"
Cohesion: 0.33
Nodes (3): data(), make_book(), test_bad_row_rejected_before_writes()

### Community 134 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

### Community 140 - "application/local_ai.py"
Cohesion: 0.05
Nodes (52): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Файлы и архитектура (+44 more)

### Community 142 - "ResultMessage"
Cohesion: 0.20
Nodes (9): ResultMessage, DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique() (+1 more)

## Knowledge Gaps
- **2 isolated node(s):** `triz-dss`, `PYTHONPATH`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1126 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `construction_dialog.py`, `EvaluationDialog`, `initialize_knowledge`, `application/local_ai.py`, `json`, `FactCard`, `Background`, `LLMProvider`, `dataclasses`, `workbook_lexicon.py`, `main.py`, `collections_abc`, `pytest`, `WorkflowResult`, `LocalAITab`, `test_effects.py`, `answer_widget.py`, `.run_analysis`, `analyze`, `create_database_engine`, `deterministic_solver.py`, `make_result`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `test_ui_redesign.py`, `HardwareReport`, `test_db_errors.py`, `WorkerSession`, `Requirement`, `xlsx_dictionary.py`, `RuleDialog`?**
  _High betweenness centrality (0.080) - this node is a cross-community bridge._
- **Are the 103 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `Skip`) actually correct?**
  _`MainWindow` has 103 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss`, `PYTHONPATH` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `triz_pipeline.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10253699788583509 - nodes in this community are weakly interconnected._
- **Why does `LocalAITab` connect `LocalAITab` to `HardwareReport`, `triz_gui_worker.py`, `MainWindow`, `application/local_ai.py`, `ResultMessage`, `test_local_ai_cloud_infra_gui.py`, `feasibility.py`, `LocalAIWorkerProcess`, `LLMProvider`, `WorkerSession`, `make_result`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `test_ui_redesign.py`, `test_triz_application_batches.py`, `AnalyzeRequest`, `main.py`, `collections_abc`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Are the 68 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 68 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02247191011235955 - nodes in this community are weakly interconnected._