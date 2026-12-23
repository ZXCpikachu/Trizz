# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~351,848 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2976 nodes · 8946 edges · 140 communities (96 shown, 44 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 1752 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `23c84d4c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- load_workbook_lexicon
- Журнал работ
- test_local_ai_providers.py
- create_database_engine
- re
- construction_dialog.py
- _LiveSampler
- matching.py
- infrastructure/models.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- sys
- domains.py
- triz-dss
- QDialog
- infrastructure/models.py
- CredentialStore
- text.py
- synthesis.py
- workflow.py
- triz_api_runner.py
- run_selection_stage
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- normalized_fact
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- infrastructure/local_ai.py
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
- Engine
- domain_repository.py
- test_local_ai_credentials.py
- triz_gui_worker.py
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- _stop_process
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- workbook_lexicon.py
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- test_local_ai_question_dedup.py
- database.py
- triz_search.py
- apply_overrides
- AnalysisSession
- test_db_errors.py
- .evaluate_solution
- feasibility.py
- infrastructure/local_ai.py
- triz_api_runner.py
- ClarificationMessage
- triz_pipeline.py
- test_local_ai_gui.py
- EvaluationDialog
- run_pipeline
- reweight
- load_workbook_lexicon
- LlamaCliRunner
- AnalyzeRequest
- LocalAITab
- RuntimeStatus
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- question_key
- test_local_ai_question_filter.py
- main.py
- WorkerSession
- test_triz_selection_filter.py
- TRIZ DSS
- ._ai_ui_active
- RuleDialog
- ._invalidate_results
- run_critique_stage
- pathlib
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- test_model_list_session_success_error_and_cancel
- .task_changed
- application/local_ai.py
- audit_workbook_duplicates.py
- start.sh
- ClarificationMessage
- test_triz_reselection_pipeline.py
- triz_strategy.py
- xlsx_dictionary.py
- rule_editor.py
- test_background.py
- main.py
- ._build_method_card
- PrincipleDialog
- test_local_ai_live_qwen.py
- GRAPHIFY.md
- FakeResponse

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `LocalAITab` - 99 edges
3. `Журнал работ` - 99 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 66 edges
9. `ErrorMessage` - 56 edges
10. `WorkerSession` - 54 edges

## Surprising Connections (you probably didn't know these)
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py

## Import Cycles
- None detected.

## Communities (140 total, 44 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.17
Nodes (3): CancelRequest, LocalAIWorkerProcess, _short()

### Community 1 - "Журнал работ"
Cohesion: 0.03
Nodes (78): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+70 more)

### Community 2 - "test_local_ai_providers.py"
Cohesion: 0.12
Nodes (23): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_cloud_worker_resource_check_skips_llama_gguf_and_cuda() (+15 more)

### Community 3 - "create_database_engine"
Cohesion: 0.14
Nodes (25): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+17 more)

### Community 4 - "re"
Cohesion: 0.16
Nodes (11): Contradiction, _compiled(), detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements() (+3 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.13
Nodes (15): ConstructionDialog, Construction, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions() (+7 more)

### Community 7 - "matching.py"
Cohesion: 0.13
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "infrastructure/models.py"
Cohesion: 0.09
Nodes (21): validate_text(), _refresh_metric(), Base, LexicalAlias, Principle, ProductionRule, SolutionTemplate, create_template() (+13 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (42): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+34 more)

### Community 10 - "analyze"
Cohesion: 0.11
Nodes (18): Constraint, analyze(), _known_objects(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix() (+10 more)

### Community 11 - "sys"
Cohesion: 0.12
Nodes (7): _live_env(), test_live_qwen_worker_tube_with_continue_finish_true(), _rag_python(), _require_real_search_env(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical(), test_full_startup_initializes_isolated_database()

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.18
Nodes (8): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods(), test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order()

### Community 21 - "CredentialStore"
Cohesion: 0.18
Nodes (6): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, _all_provider_value(), credentials_path(), CredentialStore, _provider_value()

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (32): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+24 more)

### Community 23 - "synthesis.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 24 - "workflow.py"
Cohesion: 0.16
Nodes (18): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+10 more)

### Community 25 - "triz_api_runner.py"
Cohesion: 0.16
Nodes (3): ApiChatRunner, clean_prompt(), _http_error_message()

### Community 26 - "run_selection_stage"
Cohesion: 0.11
Nodes (21): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Проверки и ограничения, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов (+13 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 30 - "normalized_fact"
Cohesion: 0.10
Nodes (7): AnalysisPayload, _clean_str(), _clean_str_list(), ContractModel, PreliminaryEstimate, RetrievalItem, RetrievalPayload

### Community 31 - "Архитектурные решения"
Cohesion: 0.08
Nodes (25): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+17 more)

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.28
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "infrastructure/local_ai.py"
Cohesion: 0.07
Nodes (19): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели (+11 more)

### Community 36 - "MainWindow"
Cohesion: 0.10
Nodes (32): Дополнение (22.12.2026): метки и изоляция режимов, MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context() (+24 more)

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
Cohesion: 0.40
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "10. База знаний ТРИЗ"
Cohesion: 0.67
Nodes (3): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ

### Community 49 - "seed_domains"
Cohesion: 0.21
Nodes (10): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+2 more)

### Community 57 - "main.py"
Cohesion: 0.19
Nodes (15): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+7 more)

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.16
Nodes (18): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "test_local_ai_credentials.py"
Cohesion: 0.17
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 62 - "triz_gui_worker.py"
Cohesion: 0.05
Nodes (30): Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, AnswersRequest, ContinueRequest, edits_prompt_text(), cards_by_id() (+22 more)

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.09
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.07
Nodes (39): Rule, RuleRepository, textual_requirements(), clean(), context(), identity(), normalized(), render() (+31 more)

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (22): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+14 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "workbook_lexicon.py"
Cohesion: 0.19
Nodes (6): _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation()

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.11
Nodes (21): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values(), build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt() (+13 more)

### Community 74 - "test_local_ai_question_dedup.py"
Cohesion: 0.18
Nodes (9): validate_catalog_references(), DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique() (+1 more)

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.06
Nodes (46): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+38 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.16
Nodes (19): 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics(), _extract_components() (+11 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.08
Nodes (48): create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), create_rule(), seed_principles() (+40 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (86): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+78 more)

### Community 82 - "infrastructure/local_ai.py"
Cohesion: 0.19
Nodes (3): LocalAIStartError, _missing_key_message(), resolve_api_key()

### Community 83 - "triz_api_runner.py"
Cohesion: 0.13
Nodes (5): _build_opener(), _clean_session_id(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 84 - "ClarificationMessage"
Cohesion: 0.28
Nodes (8): make_result_message(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans(), test_qprocess_worker_error_crash_and_restart(), test_qprocess_worker_shutdown_cleans_tmp_and_child(), test_qprocess_worker_success_answers_and_cleanup(), test_request_is_not_passed_via_command_line()

### Community 85 - "triz_pipeline.py"
Cohesion: 0.10
Nodes (40): _build_feasibility_contexts(), build_idea_recovery_prompt(), build_local_critique_prompt(), build_selection_recovery_prompt(), _bullets(), _check_forbidden(), _clean_str(), _compact_analysis_brief() (+32 more)

### Community 86 - "test_local_ai_gui.py"
Cohesion: 0.16
Nodes (18): FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_one_at_a_time_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history() (+10 more)

### Community 88 - "run_pipeline"
Cohesion: 0.08
Nodes (23): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Протокол worker и поток стадий, Файлы и архитектура, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, build_analysis_prompt(), isolated_env(), LlamaCliRunner, LLMError (+15 more)

### Community 89 - "reweight"
Cohesion: 0.10
Nodes (18): assess_principles(), PrincipleAssessment, reassess(), reweight(), WorkflowResult, SelectionTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore() (+10 more)

### Community 90 - "load_workbook_lexicon"
Cohesion: 0.25
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 91 - "LlamaCliRunner"
Cohesion: 0.10
Nodes (13): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+5 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.11
Nodes (13): AnalyzeRequest, FakeProcedureRunner, _fake_default_runner(), test_contract_rejects_extra_fields_and_model_scores(), test_request_models_validate_answers_and_limits(), test_validate_catalog_references_uses_catalog_only(), test_worker_default_runner_writes_only_to_unique_tmp(), test_worker_rejects_tmp_outside_root() (+5 more)

### Community 94 - "RuntimeStatus"
Cohesion: 0.15
Nodes (3): RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.25
Nodes (7): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_contract_allows_empty_questions_only_in_final_methods(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "main.py"
Cohesion: 0.17
Nodes (20): ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights(), validate_fuzzy_threshold() (+12 more)

### Community 100 - "WorkerSession"
Cohesion: 0.08
Nodes (13): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, AnswerGroup, apply_task_edits(), _split_edit_list(), task_digest(), TaskCard, TaskContextEdits, test_contract_task_edits_continue_and_model_idea_validation() (+5 more)

### Community 101 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 103 - "._ai_ui_active"
Cohesion: 0.13
Nodes (3): missing_questions(), Question, test_limits_priority_and_unknown()

### Community 107 - "run_critique_stage"
Cohesion: 0.17
Nodes (18): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_critique_payload(), parse_critiques_partial(), run_application_stage() (+10 more)

### Community 108 - "pathlib"
Cohesion: 0.13
Nodes (4): _isolate_credentials(), _ids_from_prompt(), test_format_answers_yes_no_and_skip_semantics(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "test_model_list_session_success_error_and_cancel"
Cohesion: 0.15
Nodes (5): CancelledMessage, test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 112 - "application/local_ai.py"
Cohesion: 0.09
Nodes (28): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Поведение и границы, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, AnswerItem, build_answer_summary(), build_method_ratings(), ConstraintStatus, determine_winner() (+20 more)

### Community 117 - "ClarificationMessage"
Cohesion: 0.10
Nodes (24): ClarificationMessage, ClarificationMethod, ProgressMessage, TaskCardMessage, make_analysis(), make_clarification(), make_methods(), make_result() (+16 more)

### Community 118 - "test_triz_reselection_pipeline.py"
Cohesion: 0.22
Nodes (11): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+3 more)

### Community 119 - "triz_strategy.py"
Cohesion: 0.18
Nodes (9): test_matrix_verified_empty_and_unresolved_are_distinct(), test_no_guessing_outside_catalog(), test_permission_is_not_availability(), test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), shortlist() (+1 more)

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.07
Nodes (19): DictionaryButton, DictionaryJob, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary(), data() (+11 more)

### Community 129 - "rule_editor.py"
Cohesion: 0.10
Nodes (15): normalized_fact(), evaluate(), infer(), InferenceResult, invert(), leaves(), applicable_questions(), delete_rule() (+7 more)

### Community 130 - "test_background.py"
Cohesion: 0.17
Nodes (6): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 131 - "main.py"
Cohesion: 0.07
Nodes (8): Skip, apply_overrides(), scenario_prompts(), _calculate(), _load_questions(), FactCard, test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 132 - "._build_method_card"
Cohesion: 0.16
Nodes (5): _bullets(), _is_non_catalog_method(), _method_display_ref(), _plain_label(), _strip_model_ids()

### Community 134 - "PrincipleDialog"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 135 - "test_local_ai_live_qwen.py"
Cohesion: 0.26
Nodes (8): _linux_snapshot_processes(), _linux_working_set_bytes(), _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), _win_snapshot_processes(), _win_working_set_bytes(), _working_set_bytes()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 918 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **44 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `rank()` connect `application/local_ai.py` to `DEVELOPMENT_PLAN.md`, `reweight`, `FactCard`, `infrastructure/local_ai.py`, `main.py`, `Инструкции для работы над TRIZ DSS`, `TRIZ DSS`, `Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI`, `19. Пользовательский интерфейс`, `1. Общие сведения`, `test_local_ai_gui.py`, `ClarificationMessage`, `run_pipeline`, `workflow.py`, `run_selection_stage`, `Техническое задание на разработку TRIZ DSS`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02564102564102564 - nodes in this community are weakly interconnected._
- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `infrastructure/local_ai.py`, `WorkerSession`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `run_critique_stage`, `AnalysisSession`, `application/local_ai.py`, `feasibility.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `CredentialStore`, `run_pipeline`, `run_selection_stage`, `LlamaCliRunner`, `domain_repository.py`, `triz_gui_worker.py`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_local_ai_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11553030303030302 - nodes in this community are weakly interconnected._