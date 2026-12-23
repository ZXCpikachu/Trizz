# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~351,229 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2968 nodes · 9032 edges · 129 communities (90 shown, 39 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 1833 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fb60aadc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- load_workbook_lexicon
- Журнал работ
- test_local_ai_providers.py
- create_database_engine
- re
- construction_dialog.py
- test_evaluation.py
- matching.py
- expert_knowledge.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- ProviderCheckMessage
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
- triz_gui_worker.py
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
- seed_domains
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
- test_triz_reselection_pipeline.py
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- triz_strategy.py
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- text.py
- TypedAnswer
- triz_pipeline.py
- verify_matrix_supplement.py
- database.py
- triz_search.py
- apply_overrides
- AnalysisSession
- test_db_errors.py
- .__init__
- feasibility.py
- test_selection.py
- domain/models.py
- test_triz_selection_filter.py
- triz_pipeline.py
- make_result
- EvaluationDialog
- run_process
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
- RuleDialog
- run_critique_stage
- test_worker_yes_no_skip_answers_reach_all_repeated_prompts
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- EmptyCatalogIdeaRunner
- MultiRoundRunner
- audit_workbook_duplicates.py
- start.sh
- application/local_ai.py
- _isolate_credentials
- xlsx_dictionary.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `LocalAITab` - 120 edges
3. `Журнал работ` - 97 edges
4. `LLMProvider` - 73 edges
5. `create_database_engine()` - 73 edges
6. `analyze()` - 71 edges
7. `solve()` - 71 edges
8. `migrate()` - 69 edges
9. `LocalAIWorkerProcess` - 67 edges
10. `ErrorMessage` - 58 edges

## Surprising Connections (you probably didn't know these)
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `1.1. Основные ограничения` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (129 total, 39 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.10
Nodes (12): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LocalAIWorkerProcess, _missing_key_message(), _short(), make_result_message(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans() (+4 more)

### Community 1 - "Журнал работ"
Cohesion: 0.03
Nodes (76): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+68 more)

### Community 2 - "test_local_ai_providers.py"
Cohesion: 0.06
Nodes (27): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data() (+19 more)

### Community 3 - "create_database_engine"
Cohesion: 0.09
Nodes (29): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+21 more)

### Community 4 - "re"
Cohesion: 0.16
Nodes (11): Contradiction, _compiled(), detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements() (+3 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.13
Nodes (15): ConstructionDialog, Construction, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions() (+7 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.05
Nodes (23): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry(), _linux_snapshot_processes(), _linux_working_set_bytes() (+15 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "expert_knowledge.py"
Cohesion: 0.18
Nodes (12): validate_text(), _refresh_metric(), ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+4 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.04
Nodes (45): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+37 more)

### Community 10 - "analyze"
Cohesion: 0.13
Nodes (16): Constraint, analyze(), _known_objects(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+8 more)

### Community 11 - "ProviderCheckMessage"
Cohesion: 0.08
Nodes (13): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, parse_worker_message(), ProviderCheckMessage, ProviderCheckRequest, StageMeta (+5 more)

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "QDialog"
Cohesion: 0.12
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.17
Nodes (10): ErrorMessage, AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps() (+2 more)

### Community 21 - "CredentialStore"
Cohesion: 0.12
Nodes (13): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), FakeBackend, _select_provider() (+5 more)

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (32): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+24 more)

### Community 23 - "synthesis.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 24 - "test_startup.py"
Cohesion: 0.13
Nodes (15): ConstraintStatus, RuleRepository, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+7 more)

### Community 25 - "triz_api_runner.py"
Cohesion: 0.07
Nodes (9): ApiChatRunner, _build_opener(), clean_prompt(), _clean_session_id(), _http_error_message(), _network_error_message(), _NoRedirectHandler, _validate_endpoint() (+1 more)

### Community 26 - "run_critique_stage"
Cohesion: 0.09
Nodes (26): Файлы и архитектура, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, build_analysis_prompt(), _enrich_items(), is_empty_selection_failure(), merge_repeated_retrieval_pool() (+18 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.07
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 30 - "normalized_fact"
Cohesion: 0.10
Nodes (3): AnalysisPayload, _clean_str(), _clean_str_list()

### Community 31 - "Архитектурные решения"
Cohesion: 0.09
Nodes (23): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+15 more)

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.22
Nodes (4): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Граф проекта Graphify, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "triz_gui_worker.py"
Cohesion: 0.08
Nodes (21): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, CancelledMessage, ModelInfo, ModelsMessage, ModelsRequest, test_models_request_and_message_contract() (+13 more)

### Community 36 - "MainWindow"
Cohesion: 0.09
Nodes (34): MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context() (+26 more)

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

### Community 49 - "seed_domains"
Cohesion: 0.20
Nodes (12): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), seed_domains(), update_domain() (+4 more)

### Community 57 - "main.py"
Cohesion: 0.23
Nodes (12): _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow(), test_worker_repeated_open_question_filtered_without_retry_or_fallback(), test_worker_repeated_selection_api_error_is_not_replaced_by_fallback() (+4 more)

### Community 58 - "PrincipleDialog"
Cohesion: 0.06
Nodes (8): _bullets(), _clear_layout(), _is_non_catalog_method(), LocalAITab, _method_display_ref(), _plain_label(), _strip_model_ids(), _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.11
Nodes (18): LocalAIStartError, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "sqlalchemy_orm"
Cohesion: 0.09
Nodes (8): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_invalid_tokens(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 62 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.07
Nodes (30): textual_requirements(), clean(), context(), identity(), normalized(), render(), block(), fill() (+22 more)

### Community 66 - "triz_strategy.py"
Cohesion: 0.18
Nodes (9): test_matrix_verified_empty_and_unresolved_are_distinct(), test_no_guessing_outside_catalog(), test_permission_is_not_availability(), test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_pair(), principle_text(), shortlist() (+1 more)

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
Nodes (15): _clause_start(), _morphology(), _negated_before(), _negated_token_indices(), _positive_text(), _sentence_end(), _sentence_with(), split_sentences() (+7 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "triz_pipeline.py"
Cohesion: 0.07
Nodes (42): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов (+34 more)

### Community 74 - "verify_matrix_supplement.py"
Cohesion: 0.25
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.08
Nodes (40): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+32 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.18
Nodes (13): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _engineering_context(), _extract_change(), _extract_characteristics(), _extract_components() (+5 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.09
Nodes (46): create_database_engine(), data_directory(), migrate(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule(), seed_principles() (+38 more)

### Community 80 - ".__init__"
Cohesion: 0.14
Nodes (3): boolean_box(), FactCard, test_answer_without_numbers_recalculates_and_can_be_cleared()

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (90): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+82 more)

### Community 82 - "test_selection.py"
Cohesion: 0.13
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 83 - "domain/models.py"
Cohesion: 0.14
Nodes (19): Rule, Truth, normalized_fact(), evaluate(), infer(), InferenceResult, invert(), leaves() (+11 more)

### Community 84 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.10
Nodes (34): 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, _build_feasibility_contexts(), build_idea_recovery_prompt(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), extract_json_object(), _extract_raw_item() (+26 more)

### Community 86 - "make_result"
Cohesion: 0.08
Nodes (41): ClarificationMethod, LocalAIResult, make_analysis(), make_clarification(), make_methods(), make_result(), test_contract_rejects_extra_fields_and_model_scores(), _card_text() (+33 more)

### Community 88 - "run_process"
Cohesion: 0.28
Nodes (3): _run_cancellable_process(), run_process(), _stop_process()

### Community 89 - "rank"
Cohesion: 0.13
Nodes (14): rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, _calculate() (+6 more)

### Community 90 - "load_workbook_lexicon"
Cohesion: 0.29
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 91 - "LlamaCliRunner"
Cohesion: 0.09
Nodes (16): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+8 more)

### Community 92 - "ClarificationMessage"
Cohesion: 0.07
Nodes (33): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Протокол worker и поток стадий, 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, AnalyzeRequest, AnswerItem, ClarificationMessage, ProgressMessage, ResultMessage (+25 more)

### Community 93 - "PrincipleDialog"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 94 - "RuntimeStatus"
Cohesion: 0.19
Nodes (3): RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.27
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "settings.py"
Cohesion: 0.09
Nodes (22): Skip, apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold() (+14 more)

### Community 100 - "WorkerSession"
Cohesion: 0.08
Nodes (16): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, AnswerGroup, LocalAIStage, StageState, _fake_default_runner(), cards_by_id(), has_user_answers(), ResourcesUnavailable (+8 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 103 - "._ai_ui_active"
Cohesion: 0.15
Nodes (3): Дополнение (22.12.2026): метки и изоляция режимов, missing_questions(), Question

### Community 107 - "run_critique_stage"
Cohesion: 0.21
Nodes (13): _chunk_ids(), _filter_applications(), _filter_selection(), build_batch(), build_retry(), validate_single(), _run_batched_stage(), run_critique_stage() (+5 more)

### Community 108 - "test_worker_yes_no_skip_answers_reach_all_repeated_prompts"
Cohesion: 0.17
Nodes (3): _ids_from_prompt(), YesNoRunner, test_full_startup_initializes_isolated_database()

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 117 - "application/local_ai.py"
Cohesion: 0.08
Nodes (30): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, AnswersRequest, apply_task_edits(), build_answer_summary(), build_method_ratings() (+22 more)

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.08
Nodes (21): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+13 more)

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 913 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **39 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `LocalAITab` connect `PrincipleDialog` to `load_workbook_lexicon`, `ProviderCheckMessage`, `infrastructure/models.py`, `CredentialStore`, `text.py`, `triz_gui_worker.py`, `MainWindow`, `Инструкции для работы над TRIZ DSS`, `domain_repository.py`, `triz_pipeline.py`, `.__init__`, `feasibility.py`, `make_result`, `ClarificationMessage`, `RuntimeStatus`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `settings.py`, `WorkerSession`, `application/local_ai.py`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `load_workbook_lexicon` be split into smaller, more focused modules?**
  _Cohesion score 0.09714285714285714 - nodes in this community are weakly interconnected._
- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `load_workbook_lexicon`, `triz_gui_worker.py`, `WorkerSession`, `triz_pipeline.py`, `ProviderCheckMessage`, `AnalysisSession`, `feasibility.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `triz_pipeline.py`, `application/local_ai.py`, `CredentialStore`, `run_critique_stage`, `LlamaCliRunner`, `ClarificationMessage`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`?**
  _High betweenness centrality (0.073) - this node is a cross-community bridge._
- **Are the 59 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 59 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02631578947368421 - nodes in this community are weakly interconnected._