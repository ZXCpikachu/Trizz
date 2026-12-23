# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 191 files · ~353,907 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2997 nodes · 8865 edges · 151 communities (101 shown, 50 thin omitted)
- Extraction: 81% EXTRACTED · 19% INFERRED · 0% AMBIGUOUS · INFERRED: 1674 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f1169405`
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
- infrastructure/models.py
- triz_dataset.py
- text.py
- synthesis.py
- workflow.py
- ._request_json
- test_model_list_session_success_error_and_cancel
- Техническое задание на разработку TRIZ DSS
- domain/models.py
- sqlalchemy
- application/local_ai.py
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
- test_local_ai_reselection.py
- .start_analysis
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
- missing_questions
- Any
- test_local_ai_gui.py
- _is_non_catalog_method
- run_idea_recovery_stage
- reweight
- CancelledMessage
- LlamaCliRunner
- AnalyzeRequest
- LocalAITab
- test_constructions.py
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- .task_changed
- extract_json_object
- pytest
- WorkerSession
- test_synthesis.py
- TRIZ DSS
- main.py
- ._invalidate_display
- triz_pipeline.py
- YesNoRunner
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- principle_dialog.py
- start.sh
- question_key
- test_local_ai_rework.py
- .evaluate_solution
- xlsx_dictionary.py
- domain/models.py
- Domain
- GRAPHIFY.md
- ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)
- triz_strategy.py
- test_local_ai_question_dedup.py
- test_triz_reselection_pipeline.py
- verify_matrix_supplement.py
- QuestionFilterRunner
- local_ai_worker_harness.py
- LLMProvider
- EvaluationDialog
- load_workbook_lexicon
- ._weights_changed
- RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)
- Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026
- Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `Журнал работ` - 104 edges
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
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py
- `1.1. Основные ограничения` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py
- `27. Критерии приёмки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (151 total, 50 thin omitted)

### Community 0 - "workflow.py"
Cohesion: 0.17
Nodes (19): Rule, RuleRepository, leaves(), clean(), context(), identity(), normalized(), render() (+11 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (81): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+73 more)

### Community 2 - "test_local_ai_providers.py"
Cohesion: 0.12
Nodes (25): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_deepseek_runner_uses_own_endpoint_key_and_model() (+17 more)

### Community 3 - "create_database_engine"
Cohesion: 0.14
Nodes (25): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), Base (+17 more)

### Community 4 - "re"
Cohesion: 0.13
Nodes (14): _split_edit_list(), Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general() (+6 more)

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
Cohesion: 0.13
Nodes (12): validate_text(), _refresh_metric(), ProductionRule, SolutionTemplate, create_template(), delete_template(), list_templates(), update_template() (+4 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.15
Nodes (13): Границы, Запуск, Запуск и параметры, Источники и проверка, Источники и проверка, Локальные выдержки-кандидаты (`tools/triz_context.py`), Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI, Модели (+5 more)

### Community 10 - "analyze"
Cohesion: 0.09
Nodes (24): _candidate_method(), classify_domains(), DomainCandidate, analyze(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences() (+16 more)

### Community 11 - "Path"
Cohesion: 0.21
Nodes (6): _rag_python(), _require_real_search_env(), test_prepare_error_is_reported_via_pipeline_and_cancel(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical(), test_real_subprocess_hybrid_reaches_selection_with_open_stdin()

### Community 14 - "triz_context.py"
Cohesion: 0.19
Nodes (19): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+11 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.17
Nodes (9): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 21 - "triz_dataset.py"
Cohesion: 0.20
Nodes (12): build_dataset(), build_examples(), _clean(), find_answer_leakage(), format_answer(), format_user_prompt(), _load_triz_context(), main() (+4 more)

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (32): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+24 more)

### Community 23 - "synthesis.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 24 - "workflow.py"
Cohesion: 0.15
Nodes (18): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+10 more)

### Community 26 - "test_model_list_session_success_error_and_cancel"
Cohesion: 0.15
Nodes (5): test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_model_list_session_success_error_and_cancel(), test_provider_check_session_success_error_and_cancel(), blocking_factory(), factory()

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.06
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 30 - "application/local_ai.py"
Cohesion: 0.07
Nodes (17): AnalysisPayload, build_answer_summary(), build_method_ratings(), _clean_str(), _clean_str_list(), explain_audit_refs(), MethodRating, MethodResult (+9 more)

### Community 31 - "Архитектурные решения"
Cohesion: 0.06
Nodes (31): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+23 more)

### Community 32 - "DEVELOPMENT_PLAN.md"
Cohesion: 0.26
Nodes (3): Приёмка и доказательства, Проверка инженерных задач 19.12.2026, Время анализа серверной задачи

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.17
Nodes (12): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+4 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.12
Nodes (29): MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered() (+21 more)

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

### Community 49 - "rank"
Cohesion: 0.14
Nodes (10): rank(), Rating, reweight(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations(), test_gui_all_zero_weights_and_restore(), test_reweight_changes_order_without_losing_unknowns() (+2 more)

### Community 57 - "test_local_ai_reselection.py"
Cohesion: 0.22
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 59 - "Engine"
Cohesion: 0.11
Nodes (17): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+9 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.14
Nodes (17): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result(), test_cloud_gui_warning_masked_key_check_and_start() (+9 more)

### Community 61 - "test_local_ai_credentials.py"
Cohesion: 0.17
Nodes (7): FakeBackend, _select_provider(), test_credential_store_roundtrip_permissions_and_provider_isolation(), test_credential_store_selected_provider_and_legacy_format(), test_gui_save_button_and_provider_autorestore(), test_gui_saves_and_autofills_key_per_provider(), test_gui_saves_key_before_check_and_start_without_focus_loss()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.12
Nodes (17): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_dedup_and_block(), test_pair_requires_mutual_consent_and_no_unchecked_limits(), test_explanation_includes_known_context_and_actual_matrix_evidence(), test_explicit_goal_and_unknown_text_constraints() (+9 more)

### Community 66 - "triz_api_runner.py"
Cohesion: 0.15
Nodes (5): _build_opener(), _clean_session_id(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 67 - "QWidget"
Cohesion: 0.09
Nodes (22): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+14 more)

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
Cohesion: 0.14
Nodes (16): Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values(), build_idea_selection(), count_unique_solutions(), _dedup_tokens(), is_duplicate_solution() (+8 more)

### Community 74 - "test_xlsx_dictionary.py"
Cohesion: 0.31
Nodes (4): data(), make_book(), test_bad_row_rejected_before_writes(), test_gui_import_and_analysis()

### Community 75 - "database.py"
Cohesion: 0.09
Nodes (17): _isolate_credentials(), cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption() (+9 more)

### Community 76 - "triz_search.py"
Cohesion: 0.14
Nodes (20): card_embedding_text(), content_hash(), _dot(), E5OnnxEmbedder, _enrich_results(), _format_result_line(), _index_meta(), load_or_build_index() (+12 more)

### Community 77 - "apply_overrides"
Cohesion: 0.13
Nodes (24): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+16 more)

### Community 78 - "AnalysisSession"
Cohesion: 0.09
Nodes (27): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _engineering_context(), _extract_change() (+19 more)

### Community 79 - "test_db_errors.py"
Cohesion: 0.10
Nodes (46): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), create_rule(), seed_principles(), initialize_knowledge() (+38 more)

### Community 80 - "run_pipeline"
Cohesion: 0.07
Nodes (32): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, Файлы и архитектура, Факты, ограничения и рейтинг в GUI, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи (+24 more)

### Community 81 - "feasibility.py"
Cohesion: 0.06
Nodes (86): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+78 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.09
Nodes (12): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), _short(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans() (+4 more)

### Community 84 - "missing_questions"
Cohesion: 0.29
Nodes (3): missing_questions(), Question, SelectionTests

### Community 85 - "Any"
Cohesion: 0.11
Nodes (32): 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, _build_feasibility_contexts(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), find_forbidden_keys(), _idea_text_field(), json_type_name() (+24 more)

### Community 86 - "test_local_ai_gui.py"
Cohesion: 0.09
Nodes (33): make_clarification(), make_methods(), make_result(), make_result_message(), test_contract_rejects_extra_fields_and_model_scores(), test_rating_unknown_is_none_not_zero_and_matches_rank(), test_recommendation_rules_for_manual_constraints_and_critique(), test_validate_catalog_references_uses_catalog_only() (+25 more)

### Community 88 - "run_idea_recovery_stage"
Cohesion: 0.22
Nodes (7): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, build_idea_recovery_prompt(), run_idea_recovery_stage()

### Community 89 - "reweight"
Cohesion: 0.20
Nodes (10): assess_principles(), PrincipleAssessment, reassess(), assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero(), test_matrix_can_supply_the_primary_evidence() (+2 more)

### Community 90 - "CancelledMessage"
Cohesion: 0.05
Nodes (24): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Команды для повтора облачных мок-тестов, Облачный режим вкладки «Локальный ИИ» (22.12.2026), Официальные адреса, модели и условия (сверено 22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения (+16 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.10
Nodes (13): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+5 more)

### Community 92 - "AnalyzeRequest"
Cohesion: 0.13
Nodes (17): AnalyzeRequest, AnswerGroup, AnswerItem, AnswersRequest, CancelRequest, ContinueRequest, ContractModel, FakeProcedureRunner (+9 more)

### Community 93 - "LocalAITab"
Cohesion: 0.11
Nodes (4): _bullets(), LocalAITab, _strip_model_ids(), _task_card_lines()

### Community 94 - "test_constructions.py"
Cohesion: 0.25
Nodes (3): test_custom_construction_detects_potential_conflict(), test_invalid_templates_are_rejected(), test_unknown_kind_is_rejected()

### Community 98 - "extract_json_object"
Cohesion: 0.40
Nodes (3): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _strip_trailing_commas()

### Community 99 - "pytest"
Cohesion: 0.09
Nodes (32): apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights() (+24 more)

### Community 100 - "WorkerSession"
Cohesion: 0.06
Nodes (24): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, cards_by_id(), catalog_extras(), _configure_stdio(), emit_model(), has_user_answers(), _limit_list() (+16 more)

### Community 101 - "test_synthesis.py"
Cohesion: 0.11
Nodes (9): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising(), test_bad_inputs_and_unscored_options(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_explicit_equivalence_and_general_text(), test_invalid_tokens() (+1 more)

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 104 - "main.py"
Cohesion: 0.06
Nodes (14): Skip, normalized_fact(), applicable_questions(), delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), workbook_scenario_questions() (+6 more)

### Community 107 - "triz_pipeline.py"
Cohesion: 0.06
Nodes (44): Дополнение (22.12.2026): пакетные application/critique и частичный успех, 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, FeasibilityContext, build_analysis_prompt(), build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt() (+36 more)

### Community 108 - "YesNoRunner"
Cohesion: 0.19
Nodes (3): _ids_from_prompt(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 111 - "principle_dialog.py"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 116 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 117 - "test_local_ai_rework.py"
Cohesion: 0.10
Nodes (19): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, ClarificationMessage, ClarificationMethod, TaskCardMessage, make_analysis(), EmptyCatalogIdeaRunner, _labels_text() (+11 more)

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.07
Nodes (21): DictionaryButton, DictionaryJob, LexicalAlias, apply_dictionary(), DictionaryPlan, _flag(), load_aliases(), preview_dictionary() (+13 more)

### Community 129 - "domain/models.py"
Cohesion: 0.22
Nodes (5): evaluate(), infer(), InferenceResult, invert(), RuleTests

### Community 135 - "Domain"
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 140 - "ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)"
Cohesion: 0.15
Nodes (12): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, apply_task_edits(), edits_prompt_text(), LocalAIResult, preliminary_scores_for(), StageMeta (+4 more)

### Community 141 - "triz_strategy.py"
Cohesion: 0.18
Nodes (9): test_matrix_verified_empty_and_unresolved_are_distinct(), test_no_guessing_outside_catalog(), test_permission_is_not_availability(), test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), shortlist() (+1 more)

### Community 142 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (8): DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique(), test_worker_shows_each_unique_question_once_and_keeps_distinct_conditions()

### Community 144 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 145 - "verify_matrix_supplement.py"
Cohesion: 0.17
Nodes (9): main(), normalize(), main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu() (+1 more)

### Community 146 - "QuestionFilterRunner"
Cohesion: 0.25
Nodes (7): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_contract_allows_empty_questions_only_in_final_methods(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 147 - "local_ai_worker_harness.py"
Cohesion: 0.16
Nodes (7): _fake_default_runner(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 149 - "LLMProvider"
Cohesion: 0.14
Nodes (6): LLMProvider, LocalAIStage, RuntimeStatus, StageState, LocalAIRuntime, test_availability_missing_components_is_explicit()

### Community 151 - "load_workbook_lexicon"
Cohesion: 0.16
Nodes (9): match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive() (+1 more)

### Community 152 - "._weights_changed"
Cohesion: 0.22
Nodes (3): Дополнение (22.12.2026): метки и изоляция режимов, test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 153 - "RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026)"
Cohesion: 0.22
Nodes (9): RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Аудит базы, Команды, Модель, эмбеддинги и кэш, Ограничения RAG-пилота, Проверки, Сравнение retrieval: lexical vs hybrid, Файлы и границы (+1 more)

### Community 154 - "Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026"
Cohesion: 0.22
Nodes (9): Датасет (`tools/triz_dataset.py`), Запуск и повтор, Итог и границы, Модель, Окружение, зависимости и GPU, Первый неудачный прогон и исправление памяти, Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026, Проверки и ограничения QLoRA (+1 more)

### Community 156 - "Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026"
Cohesion: 0.29
Nodes (7): Eval на всех 40 примерах до/после, Адаптер и отдельная проверка, Изменения инструмента, Параметры и обучение, Проверки и ограничения эксперимента, Условия запуска и проверка сплита, Эксперимент QLoRA: все 159 train, 3 эпохи, 4 слоя — 21.12.2026

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 927 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **50 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `rank()` connect `rank` to `DEVELOPMENT_PLAN.md`, `workflow.py`, `FactCard`, `Инструкции для работы над TRIZ DSS`, `TRIZ DSS`, `19. Пользовательский интерфейс`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `run_pipeline`, `test_local_ai_rework.py`, `1. Общие сведения`, `test_local_ai_gui.py`, `run_idea_recovery_stage`, `CancelledMessage`, `Техническое задание на разработку TRIZ DSS`, `application/local_ai.py`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.024691358024691357 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `workflow.py`, `analyze`, `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`, `QDialog`, `load_workbook_lexicon`, `._weights_changed`, `domain/models.py`, `application/local_ai.py`, `rank`, `xlsx_dictionary.py`, `test_xlsx_dictionary.py`, `test_db_errors.py`, `test_local_ai_gui.py`, `LocalAITab`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `pytest`, `test_synthesis.py`, `._ai_ui_active`, `main.py`, `._invalidate_display`, `test_local_ai_rework.py`, `.evaluate_solution`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.075) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_local_ai_providers.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12310606060606061 - nodes in this community are weakly interconnected._