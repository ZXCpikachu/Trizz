# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~347,606 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2914 nodes · 8800 edges · 124 communities (90 shown, 34 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 1737 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `162876f8`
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
- expert_knowledge.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- AnalyzeRequest
- domains.py
- triz-dss
- QDialog
- infrastructure/models.py
- CredentialStore
- text.py
- synthesis.py
- test_startup.py
- triz_api_runner.py
- run_critique_stage
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- normalized_fact
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- ApiChatRunner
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
- GRAPHIFY.md
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1. Общие сведения
- 3. Архитектура приложения
- main.py
- PrincipleDialog
- Engine
- domain_repository.py
- sqlalchemy_orm
- MethodRating
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- local_ai_worker_harness.py
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- text.py
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- test_local_ai_worker_search.py
- database.py
- triz_search.py
- apply_overrides
- FakeBackend
- test_db_errors.py
- .evaluate_solution
- feasibility.py
- test_selection.py
- domain/models.py
- test_triz_selection_filter.py
- triz_pipeline.py
- make_result
- workflow.py
- PipelineError
- rank
- load_workbook_lexicon
- LlamaCliRunner
- ClarificationMessage
- PrincipleDialog
- RuntimeStatus
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- question_key
- test_local_ai_question_filter.py
- settings.py
- WorkerSession
- ._render_results
- TRIZ DSS
- ._ai_ui_active
- main.py
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- test_worker_yes_no_skip_answers_reach_all_repeated_prompts
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- FakeResponse
- test_provider_check_session_success_error_and_cancel
- 0007_server_goal.py
- audit_workbook_duplicates.py
- start.sh
- extract_json_object
- application/local_ai.py
- _isolate_credentials
- xlsx_dictionary.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 96 edges
3. `LocalAITab` - 92 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 62 edges
9. `ErrorMessage` - 57 edges
10. `LLMProvider` - 55 edges

## Surprising Connections (you probably didn't know these)
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (124 total, 34 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.08
Nodes (13): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), _short(), make_result_message(), make_runtime(), _pid_alive() (+5 more)

### Community 1 - "Журнал работ"
Cohesion: 0.03
Nodes (76): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+68 more)

### Community 2 - "matrix_review.py"
Cohesion: 0.14
Nodes (19): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_deepseek_runner_uses_own_endpoint_key_and_model() (+11 more)

### Community 3 - "create_database_engine"
Cohesion: 0.14
Nodes (24): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+16 more)

### Community 4 - "re"
Cohesion: 0.16
Nodes (11): Contradiction, _compiled(), detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements() (+3 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.13
Nodes (15): ConstructionDialog, Construction, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions() (+7 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.08
Nodes (13): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+5 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "expert_knowledge.py"
Cohesion: 0.13
Nodes (15): validate_text(), EvaluationDialog, _refresh_metric(), Principle, ProductionRule, SolutionTemplate, create_template(), delete_template() (+7 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.04
Nodes (45): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+37 more)

### Community 10 - "analyze"
Cohesion: 0.11
Nodes (18): Constraint, analyze(), _known_objects(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix() (+10 more)

### Community 11 - "AnalyzeRequest"
Cohesion: 0.11
Nodes (23): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Проверки облачного режима, Протокол worker и поток стадий, Режим, ключ и проверка подключения, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, AnalyzeRequest, AnswerItem, AnswersRequest (+15 more)

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "QDialog"
Cohesion: 0.15
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.17
Nodes (9): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 21 - "CredentialStore"
Cohesion: 0.11
Nodes (12): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation() (+4 more)

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (31): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+23 more)

### Community 23 - "synthesis.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 24 - "test_startup.py"
Cohesion: 0.16
Nodes (15): ConstraintStatus, _limit(), verified_checks(), check_constraints(), ConstraintCheck, Requirement, risk_conflicts(), compatible_pairs() (+7 more)

### Community 25 - "triz_api_runner.py"
Cohesion: 0.11
Nodes (7): _build_opener(), clean_prompt(), _clean_session_id(), _http_error_message(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 26 - "run_critique_stage"
Cohesion: 0.10
Nodes (27): Дополнение (22.12.2026): пакетные application/critique и частичный успех, Файлы и архитектура, 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, _chunk_ids(), _enrich_items(), is_empty_selection_failure(), normalize_critique_payload() (+19 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (11): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade() (+3 more)

### Community 30 - "normalized_fact"
Cohesion: 0.11
Nodes (5): AnalysisPayload, _clean_str(), _clean_str_list(), RetrievalItem, RetrievalPayload

### Community 31 - "Архитектурные решения"
Cohesion: 0.09
Nodes (23): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+15 more)

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.26
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+5 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.10
Nodes (31): MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch() (+23 more)

### Community 37 - "triz_catalog.py"
Cohesion: 0.07
Nodes (42): test_selection_prompt_prioritizes_blocking_unknowns_questions(), _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner() (+34 more)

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

### Community 57 - "main.py"
Cohesion: 0.23
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 58 - "PrincipleDialog"
Cohesion: 0.09
Nodes (3): _clear_layout(), LocalAITab, _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.17
Nodes (15): LLMProvider, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+7 more)

### Community 61 - "sqlalchemy_orm"
Cohesion: 0.08
Nodes (9): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), data(), make_book() (+1 more)

### Community 62 - "MethodRating"
Cohesion: 0.15
Nodes (5): _bullets(), _is_non_catalog_method(), _method_display_ref(), _plain_label(), _strip_model_ids()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.08
Nodes (24): textual_requirements(), solve(), _calculate(), test_bad_inputs_and_unscored_options(), test_measured_effect_has_priority(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_dedup_and_block(), test_explicit_equivalence_and_general_text() (+16 more)

### Community 66 - "local_ai_worker_harness.py"
Cohesion: 0.19
Nodes (6): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (22): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+14 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "text.py"
Cohesion: 0.11
Nodes (23): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+15 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.12
Nodes (19): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values() (+11 more)

### Community 74 - "test_local_ai_worker_search.py"
Cohesion: 0.12
Nodes (9): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, FakeProcedureRunner, _fake_default_runner(), _rag_python(), _require_real_search_env(), test_prepare_error_is_reported_via_pipeline_and_cancel(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical() (+1 more)

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.06
Nodes (49): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+41 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "FakeBackend"
Cohesion: 0.14
Nodes (20): AnswerGroup, ProgressMessage, make_clarification(), FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification() (+12 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.12
Nodes (43): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), create_rule(), seed_principles(), initialize_knowledge() (+35 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (90): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+82 more)

### Community 82 - "test_selection.py"
Cohesion: 0.13
Nodes (13): Rating, assess_principles(), PrincipleAssessment, reassess(), WorkflowResult, SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept() (+5 more)

### Community 83 - "domain/models.py"
Cohesion: 0.12
Nodes (15): Rule, RuleRepository, Truth, scores_for(), validate_scores(), evaluate(), infer(), InferenceResult (+7 more)

### Community 84 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.10
Nodes (37): Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, _build_feasibility_contexts(), build_idea_recovery_prompt(), build_selection_prompt(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str() (+29 more)

### Community 86 - "make_result"
Cohesion: 0.06
Nodes (33): 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, ClarificationMethod, LocalAIResult, StageMeta, make_analysis(), make_methods(), make_result(), test_contract_rejects_extra_fields_and_model_scores() (+25 more)

### Community 87 - "workflow.py"
Cohesion: 0.26
Nodes (10): clean(), context(), identity(), normalized(), render(), block(), fill(), Template (+2 more)

### Community 88 - "PipelineError"
Cohesion: 0.15
Nodes (4): ContextOverflowError, ContextOverflowError, merge_repeated_retrieval_pool(), PipelineError

### Community 89 - "rank"
Cohesion: 0.20
Nodes (9): rank(), reweight(), RankingTests, test_eight_scores_are_local_and_reweightable(), test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns(), test_unknown_score_sorts_after_known_zero() (+1 more)

### Community 90 - "load_workbook_lexicon"
Cohesion: 0.16
Nodes (9): match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive() (+1 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.08
Nodes (19): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, BudgetDecision, build_budget_decision(), detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+11 more)

### Community 92 - "ClarificationMessage"
Cohesion: 0.13
Nodes (15): ClarificationMessage, validate_catalog_references(), test_worker_default_runner_writes_only_to_unique_tmp(), test_worker_rejects_tmp_outside_root(), test_worker_session_cancel_while_waiting_answers_cleans_tmp(), test_worker_session_pause_answers_and_cleanup(), capture(), DedupRunner (+7 more)

### Community 93 - "PrincipleDialog"
Cohesion: 0.18
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 94 - "RuntimeStatus"
Cohesion: 0.17
Nodes (3): RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (10): canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task(), test_question_equivalence_keeps_different_conditions_distinct() (+2 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.27
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "settings.py"
Cohesion: 0.14
Nodes (20): ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights(), validate_fuzzy_threshold() (+12 more)

### Community 100 - "WorkerSession"
Cohesion: 0.06
Nodes (25): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, LocalAIStage, StageState, cards_by_id(), catalog_extras(), _configure_stdio(), emit_model() (+17 more)

### Community 101 - "._render_results"
Cohesion: 0.27
Nodes (3): Дополнение (22.12.2026): метки и изоляция режимов, test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 104 - "main.py"
Cohesion: 0.05
Nodes (19): boolean_box(), Skip, apply_overrides(), normalized_fact(), data_directory(), applicable_questions(), delete_rule(), enabled_fact_questions() (+11 more)

### Community 107 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.12
Nodes (24): build_analysis_prompt(), build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt(), build_local_critique_prompt(), _bullets(), _compact_analysis_brief() (+16 more)

### Community 108 - "test_worker_yes_no_skip_answers_reach_all_repeated_prompts"
Cohesion: 0.18
Nodes (4): _ids_from_prompt(), test_format_answers_yes_no_and_skip_semantics(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 112 - "0007_server_goal.py"
Cohesion: 0.70
Nodes (4): _conditions(), downgrade(), _rewrite(), upgrade()

### Community 117 - "application/local_ai.py"
Cohesion: 0.09
Nodes (24): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, apply_task_edits(), build_answer_summary(), build_method_ratings(), determine_winner() (+16 more)

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.06
Nodes (32): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+24 more)

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 895 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `load_workbook_lexicon`, `WorkerSession`, `text.py`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `test_local_ai_worker_search.py`, `AnalyzeRequest`, `feasibility.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `triz_pipeline.py`, `make_result`, `application/local_ai.py`, `CredentialStore`, `run_critique_stage`, `LlamaCliRunner`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `load_workbook_lexicon` be split into smaller, more focused modules?**
  _Cohesion score 0.08484848484848485 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `analyze`, `QDialog`, `domain/models.py`, `PrincipleDialog`, `sqlalchemy_orm`, `xlsx_dictionary.py`, `FactCard`, `FakeBackend`, `test_db_errors.py`, `.evaluate_solution`, `make_result`, `rank`, `load_workbook_lexicon`, `PrincipleDialog`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `settings.py`, `._render_results`, `._ai_ui_active`, `main.py`, `._invalidate_results`, `application/local_ai.py`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 36 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02631578947368421 - nodes in this community are weakly interconnected._