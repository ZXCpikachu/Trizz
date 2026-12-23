# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~354,489 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 3004 nodes · 8876 edges · 144 communities (92 shown, 52 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 1670 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2661e5e2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- render
- Журнал работ
- main.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- expert_knowledge.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- ui/local_ai.py
- test_local_ai_selection_recovery.py
- triz-dss
- QDialog
- Архитектурные решения
- ._ai_ui_active
- text.py
- ErrorMessage
- typing
- test_local_ai_providers.py
- StageMeta
- Техническое задание на разработку TRIZ DSS
- workbook_lexicon.py
- sqlalchemy
- field_validator
- Архитектурные решения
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
- _prompt_json
- LocalAITab
- Engine
- domain_repository.py
- .start_analysis
- xlsx_dictionary.py
- TypedAnswer
- FactCard
- test_local_ai_question_filter.py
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
- test_db_errors.py
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- Any
- Any
- FakeBackend
- ui/local_ai.py
- run_selection_stage
- reweight
- ApiChatRunner
- LlamaCliRunner
- application/local_ai.py
- pathlib
- .__init__
- ._render_results
- test_domains.py
- extract_json_object
- pytest
- triz_gui_worker.py
- test_field_cases.py
- TRIZ DSS
- missing_questions
- .__init__
- run_critique_stage
- PipelineError
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- .evaluate_solution
- test_local_ai_feasibility_ui.py
- apply_overrides
- start.sh
- question_key
- make_result
- EvaluationDialog
- json
- RuleRepository
- domain/models.py
- GRAPHIFY.md
- ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)
- test_local_ai_question_dedup.py
- audit_workbook_duplicates.py
- local_ai_worker_harness.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 106 edges
3. `LocalAITab` - 99 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 66 edges
9. `seed_principles()` - 49 edges
10. `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` - 47 edges

## Surprising Connections (you probably didn't know these)
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `ADR-030. JSON-режим облачного ответа, fallback без response_format и защита от обрезки (23.12.2026)` --references--> `_run_batched_stage()`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → tools/triz_pipeline.py
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (144 total, 52 thin omitted)

### Community 0 - "render"
Cohesion: 0.47
Nodes (5): clean(), context(), render(), block(), fill()

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (83): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+75 more)

### Community 2 - "main.py"
Cohesion: 0.06
Nodes (8): Skip, DictionaryButton, DictionaryJob, _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_invalid_tokens()

### Community 3 - "create_database_engine"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "re"
Cohesion: 0.14
Nodes (14): Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical() (+6 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.21
Nodes (10): ConstructionDialog, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction() (+2 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.08
Nodes (13): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+5 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "expert_knowledge.py"
Cohesion: 0.10
Nodes (19): validate_text(), _refresh_metric(), Base, Principle, PrincipleReference, ProductionRule, SolutionTemplate, seed_principle_references() (+11 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.05
Nodes (41): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+33 more)

### Community 10 - "analyze"
Cohesion: 0.11
Nodes (18): Constraint, analyze(), _known_objects(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix() (+10 more)

### Community 11 - "ui/local_ai.py"
Cohesion: 0.09
Nodes (14): CancelledMessage, parse_worker_message(), ProgressMessage, ProviderCheckMessage, _is_non_catalog_method(), _method_display_ref(), test_provider_check_message_contract_roundtrip_and_unknown_type(), test_provider_selection_and_secret_not_in_persisted_models() (+6 more)

### Community 14 - "test_local_ai_selection_recovery.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "Архитектурные решения"
Cohesion: 0.08
Nodes (25): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+17 more)

### Community 22 - "text.py"
Cohesion: 0.08
Nodes (38): AnswerChoice, test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory(), _app_item(), BatchRunner, _crit_item() (+30 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.07
Nodes (31): ErrorMessage, ResultMessage, AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps() (+23 more)

### Community 24 - "typing"
Cohesion: 0.14
Nodes (13): ConstraintStatus, _limit(), verified_checks(), check_constraints(), ConstraintCheck, Requirement, risk_conflicts(), Measure (+5 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.05
Nodes (36): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data() (+28 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.11
Nodes (19): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+11 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.10
Nodes (12): _morphology(), tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed() (+4 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

### Community 30 - "field_validator"
Cohesion: 0.09
Nodes (6): build_answer_summary(), _clean_str(), _clean_str_list(), explain_audit_refs(), MethodResult, PreliminaryEstimate

### Community 31 - "Архитектурные решения"
Cohesion: 0.11
Nodes (9): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, RuntimeStatus, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), LocalAIRuntime (+1 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "WorkerSession"
Cohesion: 0.14
Nodes (3): 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, WorkerSession, order()

### Community 36 - "MainWindow"
Cohesion: 0.11
Nodes (31): MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch() (+23 more)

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

### Community 49 - "rank"
Cohesion: 0.14
Nodes (15): Приёмка и доказательства, 27. Критерии приёмки, rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order() (+7 more)

### Community 57 - "_prompt_json"
Cohesion: 0.15
Nodes (15): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, build_application_prompt(), build_application_retry_prompt(), build_critique_prompt() (+7 more)

### Community 58 - "LocalAITab"
Cohesion: 0.10
Nodes (4): _clear_layout(), LocalAITab, _task_card_lines(), test_task_change_cancels_resets_and_rejects_stale_result()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (17): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result(), test_cloud_gui_warning_masked_key_check_and_start() (+9 more)

### Community 61 - ".start_analysis"
Cohesion: 0.11
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.08
Nodes (29): textual_requirements(), identity(), normalized(), Template, merge_text(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable() (+21 more)

### Community 66 - "test_local_ai_question_filter.py"
Cohesion: 0.25
Nodes (7): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_contract_allows_empty_questions_only_in_final_methods(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (21): quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_hard_soft_and_numeric_requirements() (+13 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "rule_editor.py"
Cohesion: 0.10
Nodes (10): delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), workbook_scenario_questions(), evidence(), priority(), _calculate() (+2 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.12
Nodes (20): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values(), build_idea_selection(), _bullets(), _compact_feasibility_context_prompt(), count_unique_solutions() (+12 more)

### Community 74 - "._execute"
Cohesion: 0.25
Nodes (7): cards_by_id(), emit_model(), _tokens_suffix(), analysis_stage(), build_effective_task(), retrieval_stage(), selection_stage()

### Community 75 - "database.py"
Cohesion: 0.09
Nodes (17): _isolate_credentials(), cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption() (+9 more)

### Community 76 - "triz_search.py"
Cohesion: 0.06
Nodes (48): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles() (+40 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.15
Nodes (20): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+12 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.10
Nodes (46): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule(), seed_principles() (+38 more)

### Community 80 - "run_pipeline"
Cohesion: 0.11
Nodes (16): Файлы и архитектура, build_analysis_prompt(), isolated_env(), _prepare_run_dir(), retrieve_cards(), run_analysis_stage(), _run_cancellable_process(), run_pipeline() (+8 more)

### Community 81 - "feasibility.py"
Cohesion: 0.07
Nodes (81): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+73 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.08
Nodes (18): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, ClarificationMessage, LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), resolve_api_key(), _short() (+10 more)

### Community 84 - "Any"
Cohesion: 0.29
Nodes (4): catalog_extras(), _limit_list(), _merge_batch_metas(), _short()

### Community 85 - "Any"
Cohesion: 0.14
Nodes (28): Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, _build_feasibility_contexts(), build_idea_recovery_prompt(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), _compact_application_ref() (+20 more)

### Community 86 - "FakeBackend"
Cohesion: 0.13
Nodes (17): FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history() (+9 more)

### Community 87 - "ui/local_ai.py"
Cohesion: 0.18
Nodes (4): determine_winner(), MethodRating, _bullets(), _strip_model_ids()

### Community 88 - "run_selection_stage"
Cohesion: 0.13
Nodes (18): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Факты, ограничения и рейтинг в GUI, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов (+10 more)

### Community 89 - "reweight"
Cohesion: 0.14
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 90 - "ApiChatRunner"
Cohesion: 0.07
Nodes (13): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, ModelInfo, ModelsMessage, ModelsRequest (+5 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.09
Nodes (16): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+8 more)

### Community 92 - "application/local_ai.py"
Cohesion: 0.07
Nodes (31): Проверки облачного режима, Режим, ключ и проверка подключения, AnalysisPayload, AnalyzeRequest, AnswerGroup, AnswerItem, AnswersRequest, CancelRequest (+23 more)

### Community 93 - "pathlib"
Cohesion: 0.10
Nodes (7): data_directory(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules(), data(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 96 - "test_domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 98 - "extract_json_object"
Cohesion: 0.33
Nodes (3): extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "pytest"
Cohesion: 0.13
Nodes (20): ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights(), validate_fuzzy_threshold() (+12 more)

### Community 100 - "triz_gui_worker.py"
Cohesion: 0.09
Nodes (10): _ids_from_prompt(), YesNoRunner, _configure_stdio(), has_user_answers(), main(), _message_id(), _parse_error_detail(), _redact_secrets() (+2 more)

### Community 101 - "test_field_cases.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 107 - "run_critique_stage"
Cohesion: 0.11
Nodes (24): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_application_payload(), normalize_critique_payload() (+16 more)

### Community 108 - "PipelineError"
Cohesion: 0.20
Nodes (3): ContextOverflowError, merge_repeated_retrieval_pool(), PipelineError

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.40
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 112 - "test_local_ai_feasibility_ui.py"
Cohesion: 0.36
Nodes (6): test_result_ui_shows_honest_alternatives_status(), _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected()

### Community 113 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 117 - "make_result"
Cohesion: 0.11
Nodes (19): ClarificationMethod, task_digest(), TaskCard, TaskCardMessage, make_analysis(), make_methods(), make_result(), EmptyCatalogIdeaRunner (+11 more)

### Community 120 - "json"
Cohesion: 0.08
Nodes (30): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+22 more)

### Community 129 - "domain/models.py"
Cohesion: 0.15
Nodes (15): Rule, Truth, scores_for(), validate_scores(), normalized_fact(), evaluate(), infer(), InferenceResult (+7 more)

### Community 140 - "ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)"
Cohesion: 0.09
Nodes (16): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, apply_task_edits(), build_method_ratings(), edits_prompt_text() (+8 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 147 - "local_ai_worker_harness.py"
Cohesion: 0.15
Nodes (7): _fake_default_runner(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 928 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **52 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `main.py`, `analyze`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `QDialog`, `._ai_ui_active`, `rank`, `LocalAITab`, `xlsx_dictionary.py`, `FactCard`, `test_db_errors.py`, `FakeBackend`, `pathlib`, `._render_results`, `pytest`, `test_field_cases.py`, `.__init__`, `._ai_ui_active`, `.evaluate_solution`, `make_result`, `json`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.024096385542168676 - nodes in this community are weakly interconnected._
- **Why does `rank()` connect `rank` to `domain/models.py`, `main.py`, `FactCard`, `Инструкции для работы над TRIZ DSS`, `TRIZ DSS`, `19. Пользовательский интерфейс`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `run_pipeline`, `LocalAIWorkerProcess`, `1. Общие сведения`, `FakeBackend`, `make_result`, `run_selection_stage`, `_prompt_json`, `ApiChatRunner`, `application/local_ai.py`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06485671191553545 - nodes in this community are weakly interconnected._