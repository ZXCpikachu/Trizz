# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~351,569 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2973 nodes · 8998 edges · 139 communities (92 shown, 47 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 1799 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1f125b5f`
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
- domains.py
- triz-dss
- QDialog
- infrastructure/models.py
- CredentialStore
- text.py
- synthesis.py
- typing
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
- sqlalchemy_orm
- json
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- triz_pipeline.py
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- tokenize
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- test_local_ai_question_dedup.py
- database.py
- triz_search.py
- apply_overrides
- AnalysisSession
- test_db_errors.py
- .__init__
- feasibility.py
- missing_questions
- workflow.py
- ClarificationMessage
- triz_pipeline.py
- test_local_ai_gui.py
- Requirement
- run_pipeline
- rank
- workbook_lexicon.py
- LlamaCliRunner
- AnalyzeRequest
- LocalAITab
- RuntimeStatus
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- question_key
- test_local_ai_question_filter.py
- main.py
- WorkerSession
- _prompt_json
- TRIZ DSS
- ._ai_ui_active
- pyside6_qtwidgets
- ._invalidate_results
- run_critique_stage
- test_worker_yes_no_skip_answers_reach_all_repeated_prompts
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- test_model_list_session_success_error_and_cancel
- .task_changed
- ui/local_ai.py
- audit_workbook_duplicates.py
- start.sh
- application/local_ai.py
- FakeBackend
- _isolate_credentials
- xlsx_dictionary.py
- normalized_fact
- test_background.py
- apply_overrides
- _is_non_catalog_method
- PipelineError
- split_sentences
- GRAPHIFY.md

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `LocalAITab` - 99 edges
3. `Журнал работ` - 98 edges
4. `create_database_engine()` - 73 edges
5. `LLMProvider` - 72 edges
6. `analyze()` - 71 edges
7. `solve()` - 71 edges
8. `migrate()` - 69 edges
9. `LocalAIWorkerProcess` - 66 edges
10. `ErrorMessage` - 56 edges

## Surprising Connections (you probably didn't know these)
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py

## Import Cycles
- None detected.

## Communities (139 total, 47 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.11
Nodes (5): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CancelRequest, LocalAIWorkerProcess, _missing_key_message(), _short()

### Community 1 - "Журнал работ"
Cohesion: 0.03
Nodes (77): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+69 more)

### Community 2 - "test_local_ai_providers.py"
Cohesion: 0.10
Nodes (20): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_check_connection_sends_minimal_request_without_user_data(), test_deepseek_runner_uses_own_endpoint_key_and_model() (+12 more)

### Community 3 - "create_database_engine"
Cohesion: 0.11
Nodes (29): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+21 more)

### Community 4 - "re"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.12
Nodes (15): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+7 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.08
Nodes (13): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+5 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "expert_knowledge.py"
Cohesion: 0.19
Nodes (12): validate_text(), _refresh_metric(), ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+4 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (42): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+34 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (14): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+6 more)

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.17
Nodes (9): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 21 - "CredentialStore"
Cohesion: 0.11
Nodes (15): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), FakeBackend, _select_provider() (+7 more)

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (32): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+24 more)

### Community 23 - "synthesis.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 24 - "typing"
Cohesion: 0.10
Nodes (15): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+7 more)

### Community 25 - "triz_api_runner.py"
Cohesion: 0.09
Nodes (7): ApiChatRunner, clean_prompt(), _clean_session_id(), _http_error_message(), _network_error_message(), _validate_endpoint(), LLMError

### Community 26 - "run_selection_stage"
Cohesion: 0.10
Nodes (23): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Протокол worker и поток стадий, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, format_answers() (+15 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.07
Nodes (17): data_directory(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions() (+9 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.08
Nodes (24): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+16 more)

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
Cohesion: 0.10
Nodes (21): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, CancelledMessage, ModelInfo, ModelsMessage (+13 more)

### Community 36 - "MainWindow"
Cohesion: 0.10
Nodes (31): MainWindow, test_dialog_filters_then_restores_and_resets(), edit(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch() (+23 more)

### Community 37 - "triz_catalog.py"
Cohesion: 0.05
Nodes (53): test_selection_prompt_prioritizes_blocking_unknowns_questions(), _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner() (+45 more)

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
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 57 - "main.py"
Cohesion: 0.23
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (18): LocalAIStartError, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "sqlalchemy_orm"
Cohesion: 0.10
Nodes (8): old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), test_explicit_equivalence_and_general_text(), test_invalid_tokens(), test_render_and_replay(), data(), make_book(), test_bad_row_rejected_before_writes()

### Community 62 - "json"
Cohesion: 0.07
Nodes (20): LocalAIResult, StageMeta, make_methods(), make_result(), make_result_message(), test_contract_rejects_extra_fields_and_model_scores(), test_rating_unknown_is_none_not_zero_and_matches_rank(), test_validate_catalog_references_uses_catalog_only() (+12 more)

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.09
Nodes (11): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_effects_from_knowledge_tab() (+3 more)

### Community 65 - "FactCard"
Cohesion: 0.07
Nodes (32): textual_requirements(), task_requirements(), assess_principles(), PrincipleAssessment, reassess(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable() (+24 more)

### Community 66 - "triz_pipeline.py"
Cohesion: 0.12
Nodes (14): build_analysis_prompt(), build_local_critique_prompt(), build_selection_recovery_prompt(), _bullets(), _compact_analysis_brief(), _compact_application_ref(), _compact_feasibility_context_prompt(), _normalized_prompt_text() (+6 more)

### Community 67 - "QWidget"
Cohesion: 0.11
Nodes (19): Measure, quantitative_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_comparison_negation_and_unit_prefixes() (+11 more)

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
Cohesion: 0.10
Nodes (21): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values() (+13 more)

### Community 74 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.06
Nodes (49): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles() (+41 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.13
Nodes (21): 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+13 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.09
Nodes (52): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule(), seed_principles() (+44 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (89): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+81 more)

### Community 82 - "missing_questions"
Cohesion: 0.29
Nodes (3): missing_questions(), Question, SelectionTests

### Community 83 - "workflow.py"
Cohesion: 0.15
Nodes (18): Rule, RuleRepository, clean(), context(), identity(), normalized(), render(), block() (+10 more)

### Community 84 - "ClarificationMessage"
Cohesion: 0.29
Nodes (9): ClarificationMessage, make_clarification(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans(), test_qprocess_worker_error_crash_and_restart(), test_qprocess_worker_shutdown_cleans_tmp_and_child(), test_qprocess_worker_success_answers_and_cleanup() (+1 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.15
Nodes (27): Дополнение (22.12.2026): пакетные application/critique и частичный успех, 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, build_critique_retry_prompt(), _check_forbidden(), _clean_str(), _enrich_items(), find_forbidden_keys(), _idea_text_field() (+19 more)

### Community 86 - "test_local_ai_gui.py"
Cohesion: 0.20
Nodes (17): _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_one_at_a_time_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history(), test_gui_ignores_duplicate_and_late_rounds_and_accumulates_answers() (+9 more)

### Community 87 - "Requirement"
Cohesion: 0.13
Nodes (12): Requirement, risk_conflicts(), compatible_pairs(), Recommendation, _solution_order(), EvaluationDialog, test_constraint_truth_and_unknown(), test_mandatory_constraint_filters_only_confirmed_violation() (+4 more)

### Community 88 - "run_pipeline"
Cohesion: 0.14
Nodes (13): 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, TokenCount, isolated_env(), LlamaCliRunner, main(), run_analysis_stage(), _run_cancellable_process(), run_pipeline() (+5 more)

### Community 89 - "rank"
Cohesion: 0.16
Nodes (10): rank(), Rating, reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 90 - "workbook_lexicon.py"
Cohesion: 0.14
Nodes (10): _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed() (+2 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.11
Nodes (12): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+4 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.07
Nodes (25): Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, AnalyzeRequest, AnswerItem, ProgressMessage (+17 more)

### Community 94 - "RuntimeStatus"
Cohesion: 0.15
Nodes (4): Файлы и архитектура, RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.29
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "main.py"
Cohesion: 0.14
Nodes (11): Skip, ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+3 more)

### Community 100 - "WorkerSession"
Cohesion: 0.08
Nodes (19): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, AnswerGroup, LocalAIStage, StageState, cards_by_id(), catalog_extras(), emit_model(), has_user_answers() (+11 more)

### Community 101 - "_prompt_json"
Cohesion: 0.20
Nodes (14): build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), _feasibility_prompt_block(), _filter_applications(), _filter_selection(), _prompt_json(), build_batch() (+6 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 104 - "pyside6_qtwidgets"
Cohesion: 0.08
Nodes (9): delete_rule(), _question_rules(), set_rule_enabled(), PrincipleDialog, RuleDialog, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms() (+1 more)

### Community 107 - "run_critique_stage"
Cohesion: 0.14
Nodes (10): _build_feasibility_contexts(), _chunk_ids(), _extract_raw_item(), validate_single(), _run_batched_stage(), run_critique_stage(), on_item_accepted(), validate_single() (+2 more)

### Community 108 - "test_worker_yes_no_skip_answers_reach_all_repeated_prompts"
Cohesion: 0.22
Nodes (3): _ids_from_prompt(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.40
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "test_model_list_session_success_error_and_cancel"
Cohesion: 0.15
Nodes (5): test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 112 - "ui/local_ai.py"
Cohesion: 0.12
Nodes (9): build_answer_summary(), determine_winner(), explain_audit_refs(), MethodRating, MethodResult, preliminary_scores_for(), _bullets(), _plain_label() (+1 more)

### Community 117 - "application/local_ai.py"
Cohesion: 0.08
Nodes (36): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, AnalysisPayload, AnswersRequest, apply_task_edits(), build_method_ratings(), ClarificationMethod (+28 more)

### Community 118 - "FakeBackend"
Cohesion: 0.20
Nodes (6): _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected(), FakeBackend

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.08
Nodes (22): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+14 more)

### Community 129 - "normalized_fact"
Cohesion: 0.21
Nodes (6): normalized_fact(), workbook_scenario_questions(), evidence(), priority(), _calculate(), _load_questions()

### Community 130 - "test_background.py"
Cohesion: 0.21
Nodes (6): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 131 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 917 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **47 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `construction_dialog.py`, `.analyze_task`, `analyze`, `QDialog`, `domain/models.py`, `sqlalchemy`, `xlsx_dictionary.py`, `test_db_errors.py`, `.__init__`, `workflow.py`, `test_local_ai_gui.py`, `rank`, `LocalAITab`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `main.py`, `._ai_ui_active`, `pyside6_qtwidgets`, `._invalidate_results`, `application/local_ai.py`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `load_workbook_lexicon` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._
- **Why does `Журнал работ` connect `Журнал работ` to `DEVELOPMENT_PLAN.md`, `load_workbook_lexicon`, `infrastructure/local_ai.py`, `WorkerSession`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `triz_search.py`, `AnalysisSession`, `feasibility.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `application/local_ai.py`, `triz_pipeline.py`, `CredentialStore`, `run_pipeline`, `run_selection_stage`, `LlamaCliRunner`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`?**
  _High betweenness centrality (0.070) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.025974025974025976 - nodes in this community are weakly interconnected._