# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~354,232 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 3000 nodes · 8867 edges · 150 communities (104 shown, 46 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 1670 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e390d0b3`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- workflow.py
- Журнал работ
- test_local_ai_providers.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- expert_knowledge.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- Path
- triz_context.py
- triz-dss
- QDialog
- Архитектурные решения
- triz_dataset.py
- text.py
- ErrorMessage
- workflow.py
- ApiChatRunner
- triz_gui_worker.py
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- sqlalchemy
- field_validator
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- FakeResponse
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
- ._execute
- LocalAITab
- Engine
- domain_repository.py
- test_local_ai_credentials.py
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- triz_api_runner.py
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- RuleDialog
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- test_xlsx_dictionary.py
- database.py
- triz_search.py
- apply_overrides
- AnalysisSession
- test_db_errors.py
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- _LiveSampler
- Any
- FakeBackend
- ._build_method_card
- run_selection_stage
- reweight
- CancelledMessage
- LlamaCliRunner
- AnswerGroup
- application/local_ai.py
- test_constructions.py
- Any
- test_domains.py
- extract_json_object
- pytest
- WorkerSession
- test_synthesis.py
- TRIZ DSS
- main.py
- ._invalidate_display
- run_critique_stage
- YesNoRunner
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- infrastructure/models.py
- start.sh
- question_key
- make_result
- PipelineError
- xlsx_dictionary.py
- rule_editor.py
- 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку
- split_sentences
- Domain
- GRAPHIFY.md
- ResourcesUnavailable
- ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)
- triz_strategy.py
- test_local_ai_question_dedup.py
- verify_matrix_supplement.py
- QuestionFilterRunner
- local_ai_worker_harness.py
- infrastructure/local_ai.py
- EvaluationDialog
- load_workbook_lexicon

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 105 edges
3. `LocalAITab` - 99 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 66 edges
9. `seed_principles()` - 49 edges
10. `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` - 47 edges

## Surprising Connections (you probably didn't know these)
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (150 total, 46 thin omitted)

### Community 0 - "workflow.py"
Cohesion: 0.17
Nodes (16): Rule, RuleRepository, clean(), context(), identity(), normalized(), render(), block() (+8 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (81): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+73 more)

### Community 2 - "test_local_ai_providers.py"
Cohesion: 0.13
Nodes (22): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_cloud_worker_resource_check_skips_llama_gguf_and_cuda() (+14 more)

### Community 3 - "create_database_engine"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "re"
Cohesion: 0.15
Nodes (13): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+5 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.23
Nodes (9): ConstructionDialog, create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction(), LanguageConstruction (+1 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.16
Nodes (10): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true(), _win_snapshot_processes() (+2 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "expert_knowledge.py"
Cohesion: 0.15
Nodes (14): validate_text(), _refresh_metric(), Principle, ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates() (+6 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (42): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+34 more)

### Community 10 - "analyze"
Cohesion: 0.16
Nodes (14): analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction(), test_negated_general_goal_is_not_treated_as_goal(), test_negated_or_alternative_physical_conditions_do_not_assert_conflict() (+6 more)

### Community 11 - "Path"
Cohesion: 0.18
Nodes (7): ProgressMessage, _rag_python(), _require_real_search_env(), test_prepare_error_is_reported_via_pipeline_and_cancel(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical(), test_real_subprocess_hybrid_reaches_selection_with_open_stdin()

### Community 14 - "triz_context.py"
Cohesion: 0.19
Nodes (19): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+11 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "Архитектурные решения"
Cohesion: 0.08
Nodes (25): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+17 more)

### Community 21 - "triz_dataset.py"
Cohesion: 0.20
Nodes (12): build_dataset(), build_examples(), _clean(), find_answer_leakage(), format_answer(), format_user_prompt(), _load_triz_context(), main() (+4 more)

### Community 22 - "text.py"
Cohesion: 0.08
Nodes (38): AnswerChoice, test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory(), _app_item(), BatchRunner, _crit_item() (+30 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.07
Nodes (44): ErrorMessage, ResultMessage, validate_catalog_references(), AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status() (+36 more)

### Community 24 - "workflow.py"
Cohesion: 0.17
Nodes (14): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+6 more)

### Community 25 - "ApiChatRunner"
Cohesion: 0.11
Nodes (4): ApiChatRunner, _network_error_message(), _validate_endpoint(), LLMError

### Community 26 - "triz_gui_worker.py"
Cohesion: 0.12
Nodes (10): CancelledMessage, _configure_stdio(), emit_model(), format_answers(), main(), _message_id(), ModelListSession, _parse_error_detail() (+2 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.17
Nodes (6): _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation()

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 30 - "field_validator"
Cohesion: 0.12
Nodes (3): _clean_str(), _clean_str_list(), RetrievalItem

### Community 31 - "Архитектурные решения"
Cohesion: 0.10
Nodes (8): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, RuntimeStatus, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), data_directory()

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.28
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "FakeResponse"
Cohesion: 0.16
Nodes (5): FakeResponse, test_runner_cancel_interrupts_waiting_request(), slow(), test_runner_timeout_is_bounded_and_does_not_retry(), slow()

### Community 36 - "MainWindow"
Cohesion: 0.08
Nodes (34): MainWindow, test_answer_without_numbers_recalculates_and_can_be_cleared(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_limits_priority_and_unknown() (+26 more)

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

### Community 49 - "rank"
Cohesion: 0.15
Nodes (13): rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, RankingTests (+5 more)

### Community 57 - "._execute"
Cohesion: 0.21
Nodes (8): cards_by_id(), has_user_answers(), _merge_batch_metas(), _tokens_suffix(), analysis_stage(), retrieval_stage(), selection_stage(), permission_question()

### Community 58 - "LocalAITab"
Cohesion: 0.08
Nodes (4): Дополнение (22.12.2026): метки и изоляция режимов, _clear_layout(), LocalAITab, _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.11
Nodes (17): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+9 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (18): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "test_local_ai_credentials.py"
Cohesion: 0.19
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.09
Nodes (11): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_effects_from_knowledge_tab() (+3 more)

### Community 65 - "FactCard"
Cohesion: 0.09
Nodes (24): textual_requirements(), task_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_hard_soft_and_numeric_requirements(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts() (+16 more)

### Community 66 - "triz_api_runner.py"
Cohesion: 0.15
Nodes (5): _build_opener(), clean_prompt(), _clean_session_id(), _http_error_message(), _NoRedirectHandler

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (19): Measure, quantitative_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_comparison_negation_and_unit_prefixes() (+11 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "RuleDialog"
Cohesion: 0.15
Nodes (4): delete_rule(), _question_rules(), set_rule_enabled(), RuleDialog

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.08
Nodes (31): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, FeasibilityContext (+23 more)

### Community 74 - "test_xlsx_dictionary.py"
Cohesion: 0.31
Nodes (4): data(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 75 - "database.py"
Cohesion: 0.09
Nodes (17): _isolate_credentials(), cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption() (+9 more)

### Community 76 - "triz_search.py"
Cohesion: 0.12
Nodes (22): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, build_default_embedder(), card_embedding_text(), content_hash(), _dot(), E5OnnxEmbedder, _enrich_results(), _format_result_line() (+14 more)

### Community 77 - "apply_overrides"
Cohesion: 0.13
Nodes (24): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+16 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.13
Nodes (22): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _engineering_context(), _extract_change() (+14 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.09
Nodes (49): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), seed_principle_references(), applicable_questions(), create_rule() (+41 more)

### Community 80 - "run_pipeline"
Cohesion: 0.09
Nodes (21): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Файлы и архитектура, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, build_analysis_prompt(), isolated_env(), LlamaCliRunner, main(), PipelineCancelled (+13 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (90): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+82 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.12
Nodes (4): CancelRequest, LocalAIStartError, LocalAIWorkerProcess, _short()

### Community 85 - "Any"
Cohesion: 0.11
Nodes (38): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, _build_feasibility_contexts(), build_selection_recovery_prompt(), _bullets(), _check_forbidden(), _clean_str(), _compact_analysis_brief(), _compact_application_ref() (+30 more)

### Community 86 - "FakeBackend"
Cohesion: 0.17
Nodes (18): FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history() (+10 more)

### Community 87 - "._build_method_card"
Cohesion: 0.18
Nodes (5): _bullets(), _is_non_catalog_method(), _method_display_ref(), _plain_label(), _strip_model_ids()

### Community 88 - "run_selection_stage"
Cohesion: 0.12
Nodes (19): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Протокол worker и поток стадий, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000 (+11 more)

### Community 89 - "reweight"
Cohesion: 0.13
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 90 - "CancelledMessage"
Cohesion: 0.07
Nodes (19): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели (+11 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.12
Nodes (12): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+4 more)

### Community 92 - "AnswerGroup"
Cohesion: 0.07
Nodes (19): AnswerGroup, AnswerItem, FakeProcedureRunner, test_contract_rejects_extra_fields_and_model_scores(), test_rating_unknown_is_none_not_zero_and_matches_rank(), test_recommendation_rules_for_manual_constraints_and_critique(), test_request_models_validate_answers_and_limits(), test_validate_catalog_references_uses_catalog_only() (+11 more)

### Community 93 - "application/local_ai.py"
Cohesion: 0.10
Nodes (15): 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, build_answer_summary(), build_method_ratings(), ConstraintStatus, determine_winner(), explain_audit_refs(), LocalAIStage, MethodRating (+7 more)

### Community 94 - "test_constructions.py"
Cohesion: 0.22
Nodes (4): validate_construction(), test_custom_construction_detects_potential_conflict(), test_invalid_templates_are_rejected(), test_unknown_kind_is_rejected()

### Community 95 - "Any"
Cohesion: 0.27
Nodes (3): catalog_extras(), _limit_list(), _short()

### Community 96 - "test_domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "pytest"
Cohesion: 0.06
Nodes (46): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+38 more)

### Community 100 - "WorkerSession"
Cohesion: 0.13
Nodes (3): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, WorkerSession, order()

### Community 101 - "test_synthesis.py"
Cohesion: 0.11
Nodes (12): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), field_engine(), run(), test_field_conditions(), test_field_variant_requires_extra_confirmation() (+4 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 104 - "main.py"
Cohesion: 0.10
Nodes (4): Skip, missing_questions(), Question, FactCard

### Community 106 - "._invalidate_display"
Cohesion: 0.09
Nodes (3): 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ», boolean_box(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared()

### Community 107 - "run_critique_stage"
Cohesion: 0.19
Nodes (15): _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), run_application_stage(), build_batch(), build_retry(), validate_single() (+7 more)

### Community 108 - "YesNoRunner"
Cohesion: 0.19
Nodes (3): _ids_from_prompt(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 111 - "infrastructure/models.py"
Cohesion: 0.15
Nodes (3): Base, PrincipleReference, PrincipleDialog

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 117 - "make_result"
Cohesion: 0.17
Nodes (15): ClarificationMethod, StageMeta, make_analysis(), make_methods(), make_result(), _labels_text(), _set_spin(), test_main_window_default_routes_to_ai_and_explicit_no_ai_and_unavailable_choice() (+7 more)

### Community 119 - "PipelineError"
Cohesion: 0.20
Nodes (3): ContextOverflowError, merge_repeated_retrieval_pool(), PipelineError

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.09
Nodes (18): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+10 more)

### Community 129 - "rule_editor.py"
Cohesion: 0.11
Nodes (14): Truth, normalized_fact(), evaluate(), infer(), InferenceResult, invert(), leaves(), enabled_fact_questions() (+6 more)

### Community 135 - "Domain"
Cohesion: 0.21
Nodes (10): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+2 more)

### Community 140 - "ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)"
Cohesion: 0.12
Nodes (18): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, AnalysisPayload, AnswersRequest, apply_task_edits(), ContinueRequest, ContractModel (+10 more)

### Community 141 - "triz_strategy.py"
Cohesion: 0.18
Nodes (9): test_matrix_verified_empty_and_unresolved_are_distinct(), test_no_guessing_outside_catalog(), test_permission_is_not_availability(), test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), shortlist() (+1 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 145 - "verify_matrix_supplement.py"
Cohesion: 0.17
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 146 - "QuestionFilterRunner"
Cohesion: 0.25
Nodes (7): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_contract_allows_empty_questions_only_in_final_methods(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 147 - "local_ai_worker_harness.py"
Cohesion: 0.16
Nodes (7): _fake_default_runner(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 149 - "infrastructure/local_ai.py"
Cohesion: 0.12
Nodes (16): ClarificationMessage, LocalAIRuntime, _missing_key_message(), resolve_api_key(), make_clarification(), make_result_message(), test_worker_message_roundtrip_and_stage_validation(), make_runtime() (+8 more)

### Community 151 - "load_workbook_lexicon"
Cohesion: 0.25
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 927 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Журнал работ` connect `Журнал работ` to `23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `Архитектурные решения`, `DEVELOPMENT_PLAN.md`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `domain_repository.py`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `triz_search.py`, `AnalysisSession`, `run_pipeline`, `feasibility.py`, `Any`, `run_selection_stage`, `CancelledMessage`, `LlamaCliRunner`, `application/local_ai.py`, `extract_json_object`, `WorkerSession`, `._invalidate_display`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.024691358024691357 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `workflow.py`, `analyze`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `QDialog`, `load_workbook_lexicon`, `rank`, `LocalAITab`, `xlsx_dictionary.py`, `RuleDialog`, `test_xlsx_dictionary.py`, `test_db_errors.py`, `FakeBackend`, `pytest`, `test_synthesis.py`, `._ai_ui_active`, `main.py`, `._invalidate_display`, `make_result`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_local_ai_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12688172043010754 - nodes in this community are weakly interconnected._