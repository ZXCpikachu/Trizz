# Graph Report - Trizz  (2026-12-24)

## Corpus Check
- 244 files · ~884,990 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: .ttl 5, (none) 1, .cmd 1)

## Summary
- 3811 nodes · 11388 edges · 169 communities (124 shown, 45 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 1816 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9dfc2ba7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_triz_feasibility_audit.py
- Журнал работ
- test_local_ai_selection_recovery.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- RuleDialog
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- test_local_ai_alternatives.py
- test_field_cases.py
- os
- knowledge_catalog.py
- triz_dss/__init__.py
- triz-dss
- QDialog
- LLMProvider
- apply_overrides
- text.py
- ErrorMessage
- engineering_functions.py
- test_local_ai_providers.py
- test_local_ai_worker_search.py
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- sqlalchemy
- application/local_ai.py
- KnowledgeManagerDialog
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- triz_context_budget.py
- triz_gui_worker.py
- main.py
- Инструкции для работы над TRIZ DSS
- Оценка решений по § 14–16
- Происхождение данных матрицы
- FeasibilityStatus
- test_local_ai_credentials.py
- Уточняющие вопросы (§ 9)
- HardwareStatus
- BackgroundTask
- Формирование решений по § 13
- Импорт словаря Excel
- 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5
- ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- domains.py
- knowledge_quality.py
- DictionaryButton
- Архитектурные решения
- ._recompute_rating
- Engine
- domain_repository.py
- test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers
- QuestionFilterRunner
- xlsx_dictionary.py
- triz_context.py
- test_local_ai_audit_flow.py
- Any
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- ._solutions
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- local_ai_worker_harness.py
- .__init__
- database.py
- triz_search.py
- apply_overrides
- analyze
- solve
- run_critique_stage
- feasibility.py
- LocalAIWorkerProcess
- ClarificationState
- Event
- estimate_tokens_conservative
- FakeBackend
- ._ai_ui_active
- test_ui_redesign.py
- workflow.py
- triz_catalog.py
- ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)
- make_result
- RuntimeError
- standards.py
- knowledge_search.py
- HardwareReport
- test_contradictions.py
- extract_json_object
- .run_analysis
- classes
- test_triz_selection_filter.py
- TRIZ DSS
- create_database_engine
- ._execute
- Requirement
- test_task_model_and_standards.py
- Any
- PipelineError
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- apply_overrides
- triz_api_runner.py
- collections
- math
- start.sh
- fixture
- dataclasses
- NoticeLabel
- test_local_ai_question_dedup.py
- xlsx_dictionary.py
- ._process
- triz_strategy.py
- test_triz_strategy.py
- ContractModel
- .analyze_task
- build_feasibility_context
- Рассмотрение потенциальных дубликатов знаний (24.12.2026)
- ._build_method_card
- FakeResponse
- StageMeta
- workflow.py
- test_knowledge_system.py
- LocalAITab
- knowledge_pack.py
- test_triz_reselection_pipeline.py
- test_model_list_session_success_error_and_cancel
- test_hardware.py
- rank
- json
- test_local_ai_cloud_questions.py
- ._invalidate_display
- PrincipleDialog
- README.md
- _LiveSampler
- run_selection_stage
- test_local_ai_feasibility_ui.py
- TypedAnswer

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 176 edges
2. `LocalAITab` - 130 edges
3. `Журнал работ` - 125 edges
4. `analyze()` - 81 edges
5. `create_database_engine()` - 76 edges
6. `solve()` - 71 edges
7. `migrate()` - 71 edges
8. `LocalAIWorkerProcess` - 68 edges
9. `LLMProvider` - 60 edges
10. `ErrorMessage` - 58 edges

## Surprising Connections (you probably didn't know these)
- `ADR-038. Разделы «Настроек ИИ» с навигацией и QStackedWidget (24.12.2026)` --references--> `LocalAITab`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/ui/local_ai.py
- `23.12.2026 — Уточнения по задаче: карточки по методам вместо сплошного списка` --references--> `test_clarification_questions_are_grouped_into_readable_cards()`  [INFERRED]
  docs/PROGRESS.md → tests/test_ui_redesign.py
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py

## Import Cycles
- None detected.

## Communities (169 total, 45 thin omitted)

### Community 0 - "test_triz_feasibility_audit.py"
Cohesion: 0.21
Nodes (22): AnswerPolarity, EvidenceSource, RequirementKind, RequirementOrigin, RequirementStatus, _all_met_raw(), _application_for_steps(), _cards() (+14 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (93): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+85 more)

### Community 2 - "test_local_ai_selection_recovery.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 3 - "create_database_engine"
Cohesion: 0.14
Nodes (24): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+16 more)

### Community 4 - "re"
Cohesion: 0.13
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.15
Nodes (14): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+6 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.15
Nodes (10): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true(), _win_snapshot_processes() (+2 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (44): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Единый слой знаний для RAG и датасета (23.12.2026), Запуск (+36 more)

### Community 10 - "test_local_ai_alternatives.py"
Cohesion: 0.17
Nodes (9): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 11 - "test_field_cases.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 13 - "os"
Cohesion: 0.16
Nodes (10): load_preferences(), Preferences, preferences_path(), save_analysis_mode(), save_local_cpu_mode(), save_preferences(), _valid_mode(), _isolate_credentials() (+2 more)

### Community 14 - "knowledge_catalog.py"
Cohesion: 0.18
Nodes (23): _add_function_metadata(), _apply_db_overlay(), _apply_effect_enrichments(), _apply_principle_enrichments(), _as_text_list(), build_cards(), build_static_cards(), _build_static_cards_impl() (+15 more)

### Community 16 - "triz_dss/__init__.py"
Cohesion: 0.11
Nodes (26): _add_alias(), _add_link(), apply_package(), backup_database(), _base_cards(), _history(), ImportPreview, knowledge_statistics() (+18 more)

### Community 19 - "QDialog"
Cohesion: 0.14
Nodes (3): Background, _Job, _Signals

### Community 20 - "LLMProvider"
Cohesion: 0.12
Nodes (7): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, RuntimeStatus, _all_provider_value(), credentials_path(), CredentialStore, _provider_value()

### Community 21 - "apply_overrides"
Cohesion: 0.15
Nodes (15): AccelerationCapability, BackendContext, _cuda_artifacts_present(), _default_paths(), detect_hardware(), _detect_ram_mb(), _discover_project_root(), _driver_ok() (+7 more)

### Community 22 - "text.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.23
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 24 - "engineering_functions.py"
Cohesion: 0.15
Nodes (15): _action_map(), _alias_index(), classify_text(), function_keys(), function_label(), function_labels(), function_search_text(), keys_for_actions() (+7 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.11
Nodes (29): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_cloud_retries_truncated_json_once() (+21 more)

### Community 26 - "test_local_ai_worker_search.py"
Cohesion: 0.10
Nodes (20): ADR-036. Формализованная модель задачи, маршрутизатор ТРИЗ, стандарты WUMM, уровни зрелости, поиск и управление контекстом (24.12.2026), 23 пункта отчёта, 24.12.2026 — Модернизация ядра ТРИЗ, знаний, поиска, контекста и отчёт, BudgetConfig, compact_knowledge_card(), compact_task_state(), ContextBudgetError, ContextDiagnostics (+12 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.04
Nodes (49): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ, 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 15.1. Режимы оценки (+41 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.15
Nodes (10): _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed() (+2 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.07
Nodes (18): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+10 more)

### Community 30 - "application/local_ai.py"
Cohesion: 0.06
Nodes (38): Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, AnalysisPayload, AnswersRequest, apply_task_edits(), build_answer_summary(), CancelRequest, ClarificationMessage (+30 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 10. Модернизация 24.12.2026: знания, автономное ядро, поиск, контекст, UX и отчёт — ADR-036, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22 (+5 more)

### Community 34 - "triz_context_budget.py"
Cohesion: 0.10
Nodes (12): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), format_overflow_message(), overflow_error_for(), parse_token_count() (+4 more)

### Community 35 - "triz_gui_worker.py"
Cohesion: 0.05
Nodes (26): ADR-039. Формы «Настроек ИИ» в отдельных диалогах и вопрос нагрева из знаний метода для облачного ИИ (24.12.2026), 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, 24.12.2026 — Облачный вопрос тепловой метки PH-002 и формы «Настроек ИИ» в отдельных диалогах, CancelledMessage, catalog_extras(), _configure_stdio(), emit_model(), format_answers() (+18 more)

### Community 37 - "main.py"
Cohesion: 0.06
Nodes (30): boolean_box(), Skip, data_directory(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold() (+22 more)

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.50
Nodes (4): graphify, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.20
Nodes (10): В каком порядке показаны варианты, Как ответы превращаются в баллы, Как уточнить решение, Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Предварительные оценки всех 421 решений, Пример с охлаждением процессора (+2 more)

### Community 40 - "Происхождение данных матрицы"
Cohesion: 0.40
Nodes (5): Дополнительная сверка 19.12.2026, Происхождение данных матрицы, Сверка 63 ячеек по четырём публикациям, Сверка всей сетки 39 × 39, Сверка с TRIZ Akademie, 11 декабря 2026 года

### Community 41 - "FeasibilityStatus"
Cohesion: 0.23
Nodes (16): FeasibilityStatus, build_method_ratings(), ConstraintStatus, evaluate_recommendation(), LocalAIStage, RecommendationStatus, StageState, test_recommendation_rules_for_manual_constraints_and_critique() (+8 more)

### Community 42 - "test_local_ai_credentials.py"
Cohesion: 0.18
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 43 - "Уточняющие вопросы (§ 9)"
Cohesion: 0.67
Nodes (3): Пример, Создание вопроса, Уточняющие вопросы (§ 9)

### Community 44 - "HardwareStatus"
Cohesion: 0.16
Nodes (8): choose_default_mode(), cloud_provider_configured(), ModeDecision, HardwareStatus, _report(), test_mode_policy_cloud_requires_explicit_configured_provider(), test_mode_policy_prefers_local_only_when_cuda_ready(), test_mode_policy_preserves_explicit_user_choice_and_warns()

### Community 45 - "BackgroundTask"
Cohesion: 0.17
Nodes (4): 23.12.2026 — комплексная доработка UX/UI, аппаратного выбора режима и промптов, BackgroundTask, _Runnable, _Signals

### Community 46 - "Формирование решений по § 13"
Cohesion: 0.50
Nodes (4): Настройка шаблона, От задачи к варианту, Повторы и совместимость, Формирование решений по § 13

### Community 47 - "Импорт словаря Excel"
Cohesion: 0.50
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5"
Cohesion: 0.21
Nodes (5): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, build_default_embedder(), E5OnnxEmbedder, _sha256_file(), verify_model_files()

### Community 49 - "ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)"
Cohesion: 0.25
Nodes (4): ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026), AccelerationBackend, register_acceleration_backend(), build_stylesheet()

### Community 52 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 53 - "knowledge_quality.py"
Cohesion: 0.27
Nodes (7): card_maturity(), catalog_statistics(), _clean_list(), Maturity, maturity_summary(), missing_for_maturity(), _record()

### Community 57 - "Архитектурные решения"
Cohesion: 0.07
Nodes (28): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+20 more)

### Community 58 - "._recompute_rating"
Cohesion: 0.18
Nodes (3): MethodRating, _rating_group(), SortableNumberItem

### Community 59 - "Engine"
Cohesion: 0.10
Nodes (19): test_router_selects_minimal_tool_for_each_situation(), ids(), _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item() (+11 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (19): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_analysis_click_while_model_list_finishes_starts_cloud_after(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result() (+11 more)

### Community 61 - "test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers"
Cohesion: 0.17
Nodes (4): EmptyCatalogIdeaRunner, MultiRoundRunner, test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers(), test_worker_empty_catalog_model_idea_edits_priority_and_no_questions()

### Community 62 - "QuestionFilterRunner"
Cohesion: 0.24
Nodes (7): validate_catalog_references(), _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.09
Nodes (11): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_effects_from_knowledge_tab() (+3 more)

### Community 64 - "triz_context.py"
Cohesion: 0.22
Nodes (18): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+10 more)

### Community 65 - "test_local_ai_audit_flow.py"
Cohesion: 0.23
Nodes (9): _app_item(), _contexts_from_prompt(), _prompt_ids(), _run_worker(), test_worker_audit_rejects_initial_then_targeted_alternative_passes_same_pipeline(), test_worker_audit_targeted_search_cancellation_and_error(), test_worker_audit_targeted_search_empty_keeps_partial_honest(), test_worker_audit_targeted_search_respects_max_methods() (+1 more)

### Community 66 - "Any"
Cohesion: 0.13
Nodes (4): ApiChatRunner, clean_prompt(), _http_error_message(), _TruncatedResponse

### Community 67 - "QWidget"
Cohesion: 0.13
Nodes (18): Measure, quantitative_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_comparison_negation_and_unit_prefixes() (+10 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.09
Nodes (26): MainWindow, test_ambiguous_domain_is_shown_for_user_selection(), test_analysis_shows_provenance_and_physical_separation(), test_analysis_window(), test_assessments_tab_tracks_current_task(), test_changing_task_clears_previous_answers(), test_clarification_wizard_shows_progress_and_reason(), test_conditional_recommendation_requires_answer() (+18 more)

### Community 73 - "local_ai_worker_harness.py"
Cohesion: 0.16
Nodes (6): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 74 - ".__init__"
Cohesion: 0.15
Nodes (21): _as_text_list(), build_task_model(), _classify(), _clean(), _derived_goal(), extract_explicit_facts(), _extract_general_action_goal(), _extract_propositions() (+13 more)

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.16
Nodes (20): card_embedding_text(), content_hash(), _dot(), _enrich_results(), _format_result_line(), _index_meta(), _lexical_fingerprint(), lexical_ranking() (+12 more)

### Community 77 - "apply_overrides"
Cohesion: 0.07
Nodes (39): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+31 more)

### Community 78 - "analyze"
Cohesion: 0.08
Nodes (30): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, analyze(), _clause_start(), _engineering_context() (+22 more)

### Community 79 - "solve"
Cohesion: 0.09
Nodes (24): textual_requirements(), task_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts() (+16 more)

### Community 80 - "run_critique_stage"
Cohesion: 0.12
Nodes (22): Дополнение (22.12.2026): пакетные application/critique и частичный успех, 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, StageMeta, test_contract_stage_meta_per_item_limits_and_aggregates(), _chunk_ids(), _filter_applications(), _filter_selection() (+14 more)

### Community 81 - "feasibility.py"
Cohesion: 0.11
Nodes (33): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _confirmed_risk(), conservative_aggregate(), evidence_relevant(), EvidenceRecord, _extract_checks() (+25 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.08
Nodes (13): LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), resolve_api_key(), _short(), make_runtime(), _pid_alive(), test_availability_missing_components_is_explicit() (+5 more)

### Community 83 - "ClarificationState"
Cohesion: 0.08
Nodes (22): ClarificationState, is_design_detail(), _norm(), _object_for_material(), _object_in_question(), parameter_key(), ParameterRecord, question_priority() (+14 more)

### Community 84 - "Event"
Cohesion: 0.16
Nodes (16): CandidateSolution, _catalog_card_candidate(), _clean_list(), _confirmed_fact_values(), _conflicts_with_model(), describe_candidate(), DeterministicAnalysis, _fact_alignment() (+8 more)

### Community 85 - "estimate_tokens_conservative"
Cohesion: 0.29
Nodes (6): 23.12.2026 — замер промптов после оптимизации, 24.12.2026 — замеры после сбора ранее отклонённых источников, 24.12.2026 — итоговые замеры после модернизации, Время анализа серверной задачи, Контекст и промпты, estimate_tokens_conservative()

### Community 86 - "FakeBackend"
Cohesion: 0.14
Nodes (20): AnswerGroup, make_clarification(), FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early() (+12 more)

### Community 88 - "test_ui_redesign.py"
Cohesion: 0.14
Nodes (14): _assert_no_cloud_warning_banner(), FakeBackend, _report(), test_ai_result_summary_cards_table_and_technical_toggle(), test_ai_settings_are_grouped_and_show_hardware_warning(), test_ai_settings_section_buttons_open_dialogs_and_keep_state(), test_clarification_questions_are_grouped_into_readable_cards(), test_configured_cloud_is_used_when_user_already_selected_it() (+6 more)

### Community 89 - "workflow.py"
Cohesion: 0.18
Nodes (10): assess_principles(), PrincipleAssessment, SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 90 - "triz_catalog.py"
Cohesion: 0.18
Nodes (20): _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), cards_by_id(), _clean() (+12 more)

### Community 91 - "ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)"
Cohesion: 0.07
Nodes (25): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Файлы и архитектура, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, determine_winner(), build_analysis_prompt(), isolated_env(), LlamaCliRunner (+17 more)

### Community 92 - "make_result"
Cohesion: 0.06
Nodes (30): AnalyzeRequest, AnswerItem, ProgressMessage, FakeProcedureRunner, make_methods(), make_result(), make_result_message(), _fake_default_runner() (+22 more)

### Community 93 - "RuntimeError"
Cohesion: 0.17
Nodes (18): add(), _all_name_variants(), _as_list(), choose_canonical(), key(), content_hash(), _core_payload(), DedupReport (+10 more)

### Community 94 - "standards.py"
Cohesion: 0.15
Nodes (12): _examples(), _labels(), load_standards_structure(), _parent_for(), select_for_problem(), select_standards(), _situation_rank(), situations_from_problem() (+4 more)

### Community 95 - "knowledge_search.py"
Cohesion: 0.17
Nodes (14): _build_index(), _card_field_signature(), _card_field_tokens(), _catalog_fingerprint(), _CatalogIndex, clear_search_caches(), fts5_available(), _fts5_ids() (+6 more)

### Community 96 - "HardwareReport"
Cohesion: 0.13
Nodes (5): hardware_lines(), HardwareReport, _cached_hardware_report(), clear_hardware_cache(), LocalAIRuntime

### Community 97 - "test_contradictions.py"
Cohesion: 0.18
Nodes (12): test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict(), test_physical_contradiction_is_potential_and_keeps_evidence() (+4 more)

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - ".run_analysis"
Cohesion: 0.09
Nodes (15): EvaluationDialog, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_answer_without_numbers_recalculates_and_can_be_cleared(), test_details_clear_removes_text_fields(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared() (+7 more)

### Community 100 - "classes"
Cohesion: 0.10
Nodes (19): metadata_public, metadata_unconfirmed, noncommercial, not_collected, personal_only, redistributable_cc0, redistributable_cc_by_4, unconfirmed (+11 more)

### Community 101 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.25
Nodes (8): TRIZ DSS, Единый слой знаний (23–24.12.2026), ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Обновление интерфейса и выбора режима (23.12.2026), Справочник физических эффектов, Установка и запуск

### Community 103 - "create_database_engine"
Cohesion: 0.07
Nodes (63): validate_text(), create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), _refresh_metric(), seed_expert_knowledge(), Principle (+55 more)

### Community 104 - "._execute"
Cohesion: 0.11
Nodes (21): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, sort_method_ratings(), build_alternatives_recovery_prompt() (+13 more)

### Community 105 - "Requirement"
Cohesion: 0.13
Nodes (17): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+9 more)

### Community 106 - "test_task_model_and_standards.py"
Cohesion: 0.19
Nodes (5): classification_labels(), summarize_task_model(), _model(), test_pipe_example_formalized_without_hallucinating_contradiction(), test_task_model_distinguishes_known_facts_and_explicit_contradictions()

### Community 107 - "Any"
Cohesion: 0.11
Nodes (32): ADR-031. Явно указывать в решении применяемые приёмы ТРИЗ (23.12.2026), 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 23.12.2026 — В карточке решения показываются применённые приёмы ТРИЗ, build_idea_recovery_prompt(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), _extract_raw_item() (+24 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "apply_overrides"
Cohesion: 0.28
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 111 - "triz_api_runner.py"
Cohesion: 0.11
Nodes (8): ADR-033. Ограниченный повтор сетевых сбоев облачного API (23.12.2026), 23.12.2026 — Сеть/TLS на стадии application в OpenCode Go, _build_opener(), _clean_session_id(), _is_transient_network_error(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 112 - "collections"
Cohesion: 0.18
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 113 - "math"
Cohesion: 0.16
Nodes (8): build_deterministic_analysis(), evaluate_task(), evaluate_tasks(), _ndcg_at_k(), test_general_task_model_routes_new_domain_and_contradiction_tasks(), test_independent_eval_metrics_are_reproducible_and_honest(), test_deterministic_candidates_prefer_structured_methods_and_filter_prohibitions(), main()

### Community 115 - "fixture"
Cohesion: 0.17
Nodes (12): Аудит и модернизация базы знаний TRIZ DSS (23.12.2026), Внешние источники (проверка 23.12.2026; решения пересмотрены 24.12.2026), Дополнение 24.12.2026 — данные из ранее отклонённых источников (ADR-035), Дополнение 24.12.2026 — модернизация знаний и поиска (ADR-036), Дубликаты и пересечения, Качество и ограничения, Методика, Ограничения (+4 more)

### Community 116 - "dataclasses"
Cohesion: 0.13
Nodes (8): RuleRepository, Truth, evaluate(), infer(), InferenceResult, invert(), leaves(), RuleTests

### Community 119 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.06
Nodes (31): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+23 more)

### Community 122 - "triz_strategy.py"
Cohesion: 0.26
Nodes (6): matches_purpose(), matrix_cell(), matrix_pair(), principle_text(), shortlist(), stems()

### Community 126 - "ContractModel"
Cohesion: 0.06
Nodes (18): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, ModelInfo, ModelsMessage (+10 more)

### Community 128 - "build_feasibility_context"
Cohesion: 0.36
Nodes (10): _answer_polarity(), build_feasibility_context(), add_card_list(), card_values(), _clean(), _clean_list(), detect_requirement_kind(), _make_evidence() (+2 more)

### Community 130 - "Рассмотрение потенциальных дубликатов знаний (24.12.2026)"
Cohesion: 0.33
Nodes (6): Все рассмотренные пары, Итог, Приложение: исходная выборка 226 пар и 2 пары после первого структурирования, Рассмотрение потенциальных дубликатов знаний (24.12.2026), Текущие 36 пар, Текущий результат дедупликации (после чистки метаданных функций)

### Community 132 - "._build_method_card"
Cohesion: 0.08
Nodes (10): ADR-037. Вопросы в прокручиваемых «Результатах», удаление кнопок примера/новой задачи и сетка «Базы знаний» (24.12.2026), 24.12.2026 — Вопросы в «Результатах», внутренний сброс без кнопок, сетка «Базы знаний», _bullets(), _collapsible_detail(), _detail_card(), _detail_tab(), _is_non_catalog_method(), _plain_label() (+2 more)

### Community 133 - "FakeResponse"
Cohesion: 0.20
Nodes (3): FakeResponse, test_runner_retries_transient_network_error_then_succeeds(), outcome()

### Community 134 - "StageMeta"
Cohesion: 0.15
Nodes (18): FeasibilityContext, build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt(), _build_feasibility_contexts(), build_local_critique_prompt(), _bullets() (+10 more)

### Community 136 - "workflow.py"
Cohesion: 0.18
Nodes (17): Rule, normalized_fact(), clean(), context(), identity(), normalized(), render(), block() (+9 more)

### Community 139 - "test_knowledge_system.py"
Cohesion: 0.23
Nodes (13): _db_path(), _engine(), _load_dataset_module(), _package(), test_catalog_static_packs_and_db_overlay_reflect_user_changes(), test_collection_cli_verifies_archive_and_auxiliary_dataset_skips_reference_cards(), test_dataset_explicit_exclusion_manifest_stability_and_auxiliary_categories(), test_deterministic_mode_and_knowledge_dialog_use_database() (+5 more)

### Community 140 - "LocalAITab"
Cohesion: 0.07
Nodes (5): Дополнение (22.12.2026): метки и изоляция режимов, _clear_layout(), LocalAITab, _task_card_lines(), test_ai_settings_dialogs_no_side_effects_local_cloud_and_analysis()

### Community 141 - "knowledge_pack.py"
Cohesion: 0.27
Nodes (12): bundled_pack_directory(), _clean(), entry_content_hash(), load_bundled_packages(), load_package(), LoadedPackage, PackageError, _string_list() (+4 more)

### Community 143 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 145 - "test_model_list_session_success_error_and_cancel"
Cohesion: 0.15
Nodes (5): test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 146 - "test_hardware.py"
Cohesion: 0.33
Nodes (12): _project(), _result(), _runner(), run(), test_acceleration_backend_registry_is_extensible(), test_cuda_available_with_compatible_gpu_driver_vram_and_model(), test_gpu_without_cuda_build_is_not_considered_ready(), test_insufficient_vram_status() (+4 more)

### Community 147 - "rank"
Cohesion: 0.09
Nodes (23): Границы продукта, Дополнение 24.12.2026 — статус после модернизации, Приёмка и доказательства, Поведение и границы, 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, 19.1. Решение задачи, 19.2. Результаты, 19.3. База знаний (+15 more)

### Community 148 - "json"
Cohesion: 0.09
Nodes (17): ADR-035. Сбор данных из ранее отклонённых источников: офлайн-архив, справочные записи и обогащение (24.12.2026), audit_eval_set(), audit_knowledge(), EvalSetError, load_independent_eval_tasks(), render_audit_markdown(), license_policy_summary(), load_manifest() (+9 more)

### Community 150 - "test_local_ai_cloud_questions.py"
Cohesion: 0.23
Nodes (7): CloudQuestionRunner, _run_cloud_session(), test_cloud_ph002_does_not_repeat_after_explicit_answer(), answer(), test_cloud_ph002_injects_heat_permission_question_from_method_knowledge(), test_cloud_ph002_respects_limit_and_deduplicates_heat_question(), test_cloud_ph002_skips_heat_question_when_heat_status_is_explicit()

### Community 151 - "._invalidate_display"
Cohesion: 0.17
Nodes (3): ADR-028. Убрать отдельный чекбокс подтверждения отправки облачного запроса (23.12.2026), test_dialog_filters_then_restores_and_resets(), edit()

### Community 153 - "PrincipleDialog"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 154 - "README.md"
Cohesion: 0.33
Nodes (3): Граф проекта Graphify, Итоговый отчёт: модернизация TRIZ DSS (24.12.2026), Сравнительная таблица состояний

### Community 157 - "run_selection_stage"
Cohesion: 0.11
Nodes (18): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Факты, ограничения и рейтинг в GUI, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов (+10 more)

### Community 172 - "test_local_ai_feasibility_ui.py"
Cohesion: 0.44
Nodes (6): _audit(), _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1179 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **45 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `._build_method_card`, `rank`, `LLMProvider`, `test_local_ai_worker_search.py`, `run_selection_stage`, `application/local_ai.py`, `DEVELOPMENT_PLAN.md`, `triz_context_budget.py`, `triz_gui_worker.py`, `BackgroundTask`, `22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `domain_repository.py`, `analyze`, `run_critique_stage`, `feasibility.py`, `._ai_ui_active`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `extract_json_object`, `._execute`, `Any`, `triz_api_runner.py`, `NoticeLabel`, `ContractModel`, `.analyze_task`?**
  _High betweenness centrality (0.088) - this node is a cross-community bridge._
- **Are the 84 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `LocalAITab`) actually correct?**
  _`MainWindow` has 84 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.021505376344086023 - nodes in this community are weakly interconnected._
- **Why does `LocalAITab` connect `LocalAITab` to `._build_method_card`, `test_local_ai_alternatives.py`, `rank`, `text.py`, `application/local_ai.py`, `triz_gui_worker.py`, `main.py`, `test_local_ai_credentials.py`, `test_local_ai_feasibility_ui.py`, `Архитектурные решения`, `._recompute_rating`, `domain_repository.py`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `FakeBackend`, `._ai_ui_active`, `test_ui_redesign.py`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `._execute`, `.analyze_task`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 49 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 49 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.13530655391120508 - nodes in this community are weakly interconnected._