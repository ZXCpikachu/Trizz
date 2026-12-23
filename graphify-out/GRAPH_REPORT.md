# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~355,816 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 3011 nodes · 8944 edges · 129 communities (83 shown, 46 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 1707 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `06b72fdd`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- triz_pipeline.py
- Журнал работ
- test_local_ai_selection_recovery.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- TemplateDialog
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- test_local_ai_alternatives.py
- test_xlsx_dictionary.py
- _LiveSampler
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
- Архитектурные решения
- ._update_controls
- Engine
- domain_repository.py
- test_local_ai_credentials.py
- QuestionFilterRunner
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- Any
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- normalized_fact
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- database.py
- json
- apply_overrides
- analyze
- create_database_engine
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- triz_pipeline.py
- FakeBackend
- .task_changed
- reweight
- ApiChatRunner
- LlamaCliRunner
- pathlib
- extract_json_object
- main.py
- TRIZ DSS
- run_critique_stage
- run_selection_stage
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- triz_api_runner.py
- start.sh
- question_key
- rank
- json
- GRAPHIFY.md
- application/local_ai.py
- test_local_ai_question_dedup.py
- FactCard
- local_ai_worker_harness.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 110 edges
3. `LocalAITab` - 99 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 66 edges
9. `WorkerSession` - 55 edges
10. `ErrorMessage` - 49 edges

## Surprising Connections (you probably didn't know these)
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (129 total, 46 thin omitted)

### Community 0 - "triz_pipeline.py"
Cohesion: 0.15
Nodes (17): Дополнение (22.12.2026): пакетные application/critique и частичный успех, FeasibilityContext, build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt(), build_local_critique_prompt(), _bullets() (+9 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (84): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+76 more)

### Community 2 - "test_local_ai_selection_recovery.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 3 - "create_database_engine"
Cohesion: 0.07
Nodes (39): validate_text(), _refresh_metric(), import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision (+31 more)

### Community 4 - "re"
Cohesion: 0.13
Nodes (15): Contradiction, _compiled(), Construction, detect_custom(), validate_construction(), _append_unique(), detect_causal(), detect_general() (+7 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.23
Nodes (9): ConstructionDialog, create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction(), LanguageConstruction (+1 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.15
Nodes (10): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true(), _win_snapshot_processes() (+2 more)

### Community 7 - "matching.py"
Cohesion: 0.08
Nodes (23): _candidate_method(), classify_domains(), DomainCandidate, find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position() (+15 more)

### Community 8 - "TemplateDialog"
Cohesion: 0.13
Nodes (4): EvaluationDialog, TemplateDialog, test_details_clear_removes_text_fields(), test_create_and_delete_through_dialog()

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (42): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+34 more)

### Community 10 - "test_local_ai_alternatives.py"
Cohesion: 0.18
Nodes (8): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods(), test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order()

### Community 11 - "test_xlsx_dictionary.py"
Cohesion: 0.10
Nodes (12): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_full_startup_initializes_isolated_database() (+4 more)

### Community 19 - "QDialog"
Cohesion: 0.15
Nodes (3): Background, _Job, _Signals

### Community 20 - "LLMProvider"
Cohesion: 0.18
Nodes (6): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, _all_provider_value(), credentials_path(), CredentialStore, _provider_value()

### Community 21 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 22 - "text.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.23
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 24 - "typing"
Cohesion: 0.09
Nodes (28): ConstraintStatus, Rule, RuleRepository, Truth, _limit(), scores_for(), validate_scores(), verified_checks() (+20 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.06
Nodes (32): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data() (+24 more)

### Community 26 - "test_local_ai_worker_search.py"
Cohesion: 0.12
Nodes (8): ProgressMessage, test_contract_metadata_limits_for_recovery(), _rag_python(), _require_real_search_env(), test_prepare_error_is_reported_via_pipeline_and_cancel(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical(), test_real_subprocess_hybrid_reaches_selection_with_open_stdin()

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.12
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.05
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

### Community 30 - "field_validator"
Cohesion: 0.07
Nodes (11): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, Проверки облачного режима, _clean_str(), _clean_str_list(), ModelInfo, ModelsMessage, parse_worker_message(), ProviderCheckMessage (+3 more)

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.28
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "WorkerSession"
Cohesion: 0.05
Nodes (34): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, AnswerGroup, LocalAIStage (+26 more)

### Community 36 - "MainWindow"
Cohesion: 0.05
Nodes (37): Дополнение (22.12.2026): метки и изоляция режимов, 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ», boolean_box(), MainWindow, test_effects_from_knowledge_tab(), test_answer_without_numbers_recalculates_and_can_be_cleared(), test_dialog_filters_then_restores_and_resets(), edit() (+29 more)

### Community 37 - "triz_catalog.py"
Cohesion: 0.05
Nodes (54): test_selection_prompt_prioritizes_blocking_unknowns_questions(), _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner() (+46 more)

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
Cohesion: 0.27
Nodes (9): Recommendation, reweight(), _solution_order(), WorkflowResult, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns(), test_unknown_score_sorts_after_known_zero() (+1 more)

### Community 57 - "Архитектурные решения"
Cohesion: 0.08
Nodes (26): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+18 more)

### Community 58 - "._update_controls"
Cohesion: 0.09
Nodes (3): LocalAITab, _plain_label(), _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.11
Nodes (17): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+9 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (18): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "test_local_ai_credentials.py"
Cohesion: 0.19
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 62 - "QuestionFilterRunner"
Cohesion: 0.25
Nodes (7): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_contract_allows_empty_questions_only_in_final_methods(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.08
Nodes (34): textual_requirements(), clean(), context(), identity(), normalized(), render(), block(), fill() (+26 more)

### Community 67 - "QWidget"
Cohesion: 0.11
Nodes (21): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+13 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "normalized_fact"
Cohesion: 0.19
Nodes (7): normalized_fact(), enabled_fact_questions(), workbook_scenario_questions(), evidence(), priority(), _calculate(), _load_questions()

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.15
Nodes (15): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values(), count_unique_solutions(), _dedup_tokens(), is_duplicate_solution(), merge_alternative_ideas() (+7 more)

### Community 75 - "database.py"
Cohesion: 0.09
Nodes (17): _isolate_credentials(), cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption() (+9 more)

### Community 76 - "json"
Cohesion: 0.05
Nodes (52): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, main(), normalize(), check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json() (+44 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "analyze"
Cohesion: 0.07
Nodes (39): 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, analyze(), _clause_start(), _engineering_context(), _extract_change() (+31 more)

### Community 79 - "create_database_engine"
Cohesion: 0.07
Nodes (52): create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule() (+44 more)

### Community 80 - "run_pipeline"
Cohesion: 0.10
Nodes (19): Файлы и архитектура, build_analysis_prompt(), isolated_env(), LlamaCliRunner, main(), PipelineCancelled, PipelineError, _prepare_run_dir() (+11 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (91): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): универсальная проверка жёстких ограничений, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Проверки и ограничения, 22.12.2026 — Инструкция по моделям локального ИИ в README, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity() (+83 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.08
Nodes (19): CancelledMessage, CancelRequest, ClarificationMessage, LocalAIStartError, LocalAIRuntime, LocalAIWorkerProcess, _missing_key_message(), _short() (+11 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.10
Nodes (36): ADR-031. Явно указывать в решении применяемые приёмы ТРИЗ (23.12.2026), 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 23.12.2026 — В карточке решения показываются применённые приёмы ТРИЗ, _build_feasibility_contexts(), build_idea_recovery_prompt(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str() (+28 more)

### Community 86 - "FakeBackend"
Cohesion: 0.08
Nodes (37): ClarificationMethod, make_analysis(), make_methods(), make_result(), test_result_ui_shows_honest_alternatives_status(), _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit() (+29 more)

### Community 89 - "reweight"
Cohesion: 0.13
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 90 - "ApiChatRunner"
Cohesion: 0.15
Nodes (3): ApiChatRunner, _http_error_message(), LLMError

### Community 91 - "LlamaCliRunner"
Cohesion: 0.09
Nodes (13): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+5 more)

### Community 92 - "pathlib"
Cohesion: 0.05
Nodes (25): Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Факты, ограничения и рейтинг в GUI, AnalyzeRequest, AnswerItem, FakeProcedureRunner (+17 more)

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "main.py"
Cohesion: 0.06
Nodes (29): Skip, missing_questions(), Question, ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold() (+21 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 107 - "run_critique_stage"
Cohesion: 0.14
Nodes (19): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_application_payload(), parse_applications_partial() (+11 more)

### Community 108 - "run_selection_stage"
Cohesion: 0.12
Nodes (13): Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, build_idea_selection(), build_selection_prompt(), is_empty_selection_failure(), merge_repeated_retrieval_pool(), run_idea_recovery_stage() (+5 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.40
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 111 - "triz_api_runner.py"
Cohesion: 0.13
Nodes (5): _build_opener(), _clean_session_id(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (10): canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task(), test_question_equivalence_keeps_different_conditions_distinct() (+2 more)

### Community 117 - "rank"
Cohesion: 0.16
Nodes (7): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), Поведение и границы, 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, rank(), Rating, RankingTests, test_rating_unknown_is_none_not_zero_and_matches_rank()

### Community 120 - "json"
Cohesion: 0.07
Nodes (31): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+23 more)

### Community 140 - "application/local_ai.py"
Cohesion: 0.06
Nodes (39): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, AnalysisPayload, AnswersRequest, apply_task_edits() (+31 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 147 - "local_ai_worker_harness.py"
Cohesion: 0.16
Nodes (7): _fake_default_runner(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 933 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `extract_json_object`, `WorkerSession`, `MainWindow`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `run_critique_stage`, `run_selection_stage`, `application/local_ai.py`, `analyze`, `json`, `feasibility.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `LLMProvider`, `triz_pipeline.py`, `rank`, `LlamaCliRunner`, `domain_repository.py`?**
  _High betweenness centrality (0.114) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.023809523809523808 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `FactCard`, `main.py`, `create_database_engine`, `normalized_fact`, `test_xlsx_dictionary.py`, `application/local_ai.py`, `analyze`, `create_database_engine`, `rank`, `QDialog`, `FakeBackend`, `json`, `._update_controls`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_database_engine` be split into smaller, more focused modules?**
  _Cohesion score 0.06863417982155114 - nodes in this community are weakly interconnected._