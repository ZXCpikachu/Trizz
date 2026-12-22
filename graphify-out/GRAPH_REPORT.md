# Graph Report - triz  (2026-12-22)

## Corpus Check
- 169 files · ~344,549 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .sqlite 12, (none) 1, .cmd 1)

## Summary
- 2721 nodes · 7990 edges · 120 communities (98 shown, 22 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 1218 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d8ea9aea`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- LocalAIWorkerProcess
- seed_parameters
- FakeOpener
- Principle
- MainWindow
- construction_dialog.py
- test_local_ai_live_qwen.py
- xlsx_dictionary.py
- WorkerSession
- Domain
- analyze
- ProgressMessage
- infrastructure/__init__.py
- triz-dss
- Background
- test_local_ai_alternatives.py
- json
- test_triz_application_batches.py
- test_local_ai_selection_recovery.py
- Requirement
- text.py
- test_triz_reselection_pipeline.py
- Техническое задание на разработку TRIZ DSS
- test_field_cases.py
- sqlalchemy
- field_validator
- Архитектурные решения
- DEVELOPMENT_PLAN.md
- План разработки TRIZ DSS
- 26. Этапы разработки
- test_triz_feasibility_audit.py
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
- ErrorMessage
- LocalAITab
- test_triz_context_budget.py
- test_local_ai_cloud_infra_gui.py
- test_evaluation.py
- application/local_ai.py
- test_effects.py
- TypedAnswer
- solve
- database.py
- extract_quantities
- Альтернативные решения для 200 сценариев
- triz_train.ps1
- triz_train.py
- triz_context.py
- ._render_results
- test_triz_rag.py
- triz_search.py
- test_triz_dataset.py
- AnalyzeRequest
- create_database_engine
- Domain
- feasibility.py
- test_selection.py
- domain/models.py
- ApiChatRunner
- Any
- FakeBackend
- workflow.py
- Path
- rank
- load_workbook_lexicon
- triz_context_budget.py
- test_local_ai_question_dedup.py
- test_triz_selection_filter.py
- SolutionTemplate
- E5OnnxEmbedder
- question_key
- test_local_ai_question_filter.py
- settings.py
- unique_solution_indices
- ._build_method_card
- triz_strategy.py
- ._ai_ui_active
- main.py
- .__init__
- run_critique_stage
- YesNoRunner
- test_local_ai_audit_flow.py
- test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers
- LLMProvider
- FakeBackend
- json
- pytest
- apply_overrides
- infrastructure/local_ai.py
- LLMError
- xlsx_dictionary.py
- pathlib

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 145 edges
2. `LocalAITab` - 78 edges
3. `create_database_engine()` - 73 edges
4. `analyze()` - 71 edges
5. `solve()` - 71 edges
6. `migrate()` - 69 edges
7. `Журнал работ` - 60 edges
8. `LocalAIWorkerProcess` - 58 edges
9. `seed_principles()` - 49 edges
10. `ErrorMessage` - 48 edges

## Surprising Connections (you probably didn't know these)
- `ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026)` --references--> `FactMeta`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/domain/models.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `AnalysisSession`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py
- `14 декабря 2026 — анализ текста по §6–8` --references--> `FactMeta`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/domain/models.py
- `test_physical_contradiction_is_shown_in_window()` --uses--> `MainWindow`  [INFERRED]
  tests/test_contradictions.py → src/triz_dss/main.py
- `test_gui_all_zero_weights_and_restore()` --uses--> `MainWindow`  [INFERRED]
  tests/test_reweight.py → src/triz_dss/main.py

## Import Cycles
- None detected.

## Communities (120 total, 22 thin omitted)

### Community 0 - "LocalAIWorkerProcess"
Cohesion: 0.09
Nodes (12): LocalAIStartError, LocalAIWorkerProcess, _missing_key_message(), resolve_api_key(), _short(), make_runtime(), _pid_alive(), test_qprocess_worker_cancel_stops_child_and_cleans() (+4 more)

### Community 1 - "seed_parameters"
Cohesion: 0.04
Nodes (57): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+49 more)

### Community 2 - "FakeOpener"
Cohesion: 0.11
Nodes (17): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_deepseek_runner_uses_own_endpoint_key_and_model() (+9 more)

### Community 3 - "Principle"
Cohesion: 0.10
Nodes (28): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), seed_classical_matrix(), Base, KnowledgeSource, MatrixCell (+20 more)

### Community 4 - "MainWindow"
Cohesion: 0.16
Nodes (11): Contradiction, _compiled(), detect_custom(), _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements() (+3 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.15
Nodes (15): ConstructionDialog, Construction, validate_construction(), create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions() (+7 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.10
Nodes (12): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+4 more)

### Community 7 - "xlsx_dictionary.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "WorkerSession"
Cohesion: 0.07
Nodes (16): apply_task_edits(), _split_edit_list(), TaskCard, catalog_extras(), check_resources(), format_answers(), _limit_list(), _merge_batch_metas() (+8 more)

### Community 9 - "Domain"
Cohesion: 0.29
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 10 - "analyze"
Cohesion: 0.12
Nodes (17): Constraint, analyze(), _known_objects(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+9 more)

### Community 11 - "ProgressMessage"
Cohesion: 0.09
Nodes (10): parse_worker_message(), ProgressMessage, ProviderCheckMessage, StageMeta, fake_start_process(), test_worker_message_roundtrip_and_stage_validation(), test_provider_check_message_contract_roundtrip_and_unknown_type(), test_provider_selection_and_secret_not_in_persisted_models() (+2 more)

### Community 14 - "infrastructure/__init__.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "Background"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "test_local_ai_alternatives.py"
Cohesion: 0.26
Nodes (9): ErrorMessage, AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 21 - "json"
Cohesion: 0.12
Nodes (10): LocalAIResult, make_methods(), make_result(), make_result_message(), test_contract_rejects_extra_fields_and_model_scores(), test_rating_unknown_is_none_not_zero_and_matches_rank(), test_validate_catalog_references_uses_catalog_only(), test_result_provider_and_offline_consistency() (+2 more)

### Community 22 - "test_triz_application_batches.py"
Cohesion: 0.12
Nodes (31): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+23 more)

### Community 23 - "test_local_ai_selection_recovery.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 24 - "Requirement"
Cohesion: 0.17
Nodes (14): ConstraintStatus, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck, Requirement (+6 more)

### Community 25 - "text.py"
Cohesion: 0.11
Nodes (23): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _clause_start(), _engineering_context(), _extract_change(), _extract_characteristics() (+15 more)

### Community 26 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "test_field_cases.py"
Cohesion: 0.27
Nodes (6): test_answer_without_numbers_recalculates_and_can_be_cleared(), run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.08
Nodes (15): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+7 more)

### Community 30 - "field_validator"
Cohesion: 0.11
Nodes (3): _clean_str(), _clean_str_list(), RetrievalItem

### Community 31 - "Архитектурные решения"
Cohesion: 0.12
Nodes (16): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+8 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.18
Nodes (11): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+3 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "test_triz_feasibility_audit.py"
Cohesion: 0.17
Nodes (29): AnswerPolarity, conservative_aggregate(), EvidenceSource, FeasibilityStatus, RequirementKind, RequirementOrigin, RequirementStatus, _all_met_raw() (+21 more)

### Community 36 - "MainWindow"
Cohesion: 0.11
Nodes (30): MainWindow, test_effects_from_knowledge_tab(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered() (+22 more)

### Community 37 - "triz_catalog.py"
Cohesion: 0.18
Nodes (20): _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), cards_by_id(), _clean() (+12 more)

### Community 38 - "Инструкции для работы над TRIZ DSS"
Cohesion: 0.40
Nodes (5): graphify, Границы продукта, Инструкции для работы над TRIZ DSS, Локальный запуск Graphify в Windows, Процесс и учёт

### Community 39 - "Оценка решений по § 14–16"
Cohesion: 0.22
Nodes (9): В каком порядке показаны варианты, Как уточнить решение, Критерии и веса, Объяснения и хранение, Оценка решений по § 14–16, Предварительные оценки всех 421 решений, Пример с охлаждением процессора, Проверка ограничений (+1 more)

### Community 40 - "Происхождение данных матрицы"
Cohesion: 0.50
Nodes (4): Происхождение данных матрицы, Сверка 63 ячеек по четырём публикациям, Сверка всей сетки 39 × 39, Сверка с TRIZ Akademie, 11 декабря 2026 года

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

### Community 57 - "ErrorMessage"
Cohesion: 0.23
Nodes (13): ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow(), test_worker_repeated_open_question_filtered_without_retry_or_fallback() (+5 more)

### Community 58 - "LocalAITab"
Cohesion: 0.11
Nodes (3): _clear_layout(), LocalAITab, _task_card_lines()

### Community 59 - "test_triz_context_budget.py"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "test_local_ai_cloud_infra_gui.py"
Cohesion: 0.16
Nodes (13): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result(), test_cloud_gui_warning_masked_key_check_and_start() (+5 more)

### Community 61 - "test_evaluation.py"
Cohesion: 0.09
Nodes (7): _refresh_metric(), test_bad_inputs_and_unscored_options(), test_dialog_filters_then_restores_and_resets(), edit(), test_word_answers_are_local_explained_and_overridden_by_measurements(), old_conditions(), test_upgrade_updates_only_unchanged_default_rules()

### Community 62 - "application/local_ai.py"
Cohesion: 0.08
Nodes (28): FeasibilityAudit, AnalysisPayload, build_answer_summary(), build_method_ratings(), ConstraintStatus, determine_winner(), edits_prompt_text(), evaluate_recommendation() (+20 more)

### Community 63 - "test_effects.py"
Cohesion: 0.09
Nodes (12): Catalog, Effect, load_catalog(), Original, _Review, _Revision, EffectsDialog, _filter() (+4 more)

### Community 65 - "solve"
Cohesion: 0.10
Nodes (21): textual_requirements(), solve(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_trace_only_contains_producers_and_used_facts(), test_dedup_and_block(), test_explicit_equivalence_and_general_text(), test_pair_requires_mutual_consent_and_no_unchecked_limits() (+13 more)

### Community 66 - "database.py"
Cohesion: 0.19
Nodes (7): data_directory(), main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 67 - "extract_quantities"
Cohesion: 0.11
Nodes (21): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+13 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "triz_train.ps1"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 71 - "triz_train.py"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "triz_context.py"
Cohesion: 0.19
Nodes (19): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+11 more)

### Community 74 - "._render_results"
Cohesion: 0.27
Nodes (3): test_limits_priority_and_unknown(), test_threshold_reassesses_without_reanalysis(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 75 - "test_triz_rag.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.17
Nodes (19): card_embedding_text(), content_hash(), _dot(), _enrich_results(), _format_result_line(), _index_meta(), load_or_build_index(), main() (+11 more)

### Community 77 - "test_triz_dataset.py"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "AnalyzeRequest"
Cohesion: 0.17
Nodes (11): AnalyzeRequest, test_worker_default_runner_writes_only_to_unique_tmp(), test_worker_rejects_tmp_outside_root(), test_worker_session_cancel_while_waiting_answers_cleans_tmp(), test_worker_session_pause_answers_and_cleanup(), capture(), _rag_python(), _require_real_search_env() (+3 more)

### Community 79 - "create_database_engine"
Cohesion: 0.10
Nodes (48): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule(), seed_principles() (+40 more)

### Community 80 - "Domain"
Cohesion: 0.21
Nodes (11): DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords(), update_domain(), Domain (+3 more)

### Community 81 - "feasibility.py"
Cohesion: 0.09
Nodes (41): _answer_polarity(), build_feasibility_context(), add_card_list(), card_values(), _clean(), _clean_list(), _confirmed_risk(), detect_requirement_kind() (+33 more)

### Community 82 - "test_selection.py"
Cohesion: 0.16
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 83 - "domain/models.py"
Cohesion: 0.14
Nodes (8): RuleRepository, Truth, evaluate(), infer(), InferenceResult, invert(), leaves(), RuleTests

### Community 84 - "ApiChatRunner"
Cohesion: 0.08
Nodes (8): ApiChatRunner, _build_opener(), clean_prompt(), _clean_session_id(), _http_error_message(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 85 - "Any"
Cohesion: 0.09
Nodes (45): build_analysis_prompt(), _build_feasibility_contexts(), build_idea_recovery_prompt(), build_selection_recovery_prompt(), _bullets(), _check_forbidden(), _clean_str(), _compact_application_ref() (+37 more)

### Community 86 - "FakeBackend"
Cohesion: 0.21
Nodes (17): make_clarification(), _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_one_at_a_time_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown(), test_gui_finish_early_in_next_round_keeps_previous_answer_history() (+9 more)

### Community 87 - "workflow.py"
Cohesion: 0.19
Nodes (16): Rule, Rating, clean(), context(), identity(), normalized(), render(), block() (+8 more)

### Community 88 - "Path"
Cohesion: 0.09
Nodes (19): _chunk_ids(), _enrich_items(), is_empty_selection_failure(), isolated_env(), retrieve_cards(), run_alternatives_recovery_stage(), run_analysis_stage(), run_application_stage() (+11 more)

### Community 89 - "rank"
Cohesion: 0.18
Nodes (12): rank(), compatible_pairs(), Recommendation, reweight(), _solution_order(), WorkflowResult, RankingTests, test_all_zero_weights_rejected_even_without_recommendations() (+4 more)

### Community 90 - "load_workbook_lexicon"
Cohesion: 0.13
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 91 - "triz_context_budget.py"
Cohesion: 0.07
Nodes (16): BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for(), parse_token_count() (+8 more)

### Community 92 - "test_local_ai_question_dedup.py"
Cohesion: 0.20
Nodes (9): ClarificationMessage, DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique() (+1 more)

### Community 93 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 94 - "SolutionTemplate"
Cohesion: 0.11
Nodes (10): validate_text(), EvaluationDialog, SolutionTemplate, delete_template(), list_templates(), update_template(), TemplateDialog, test_details_clear_removes_text_fields() (+2 more)

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.25
Nodes (7): validate_catalog_references(), _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "settings.py"
Cohesion: 0.27
Nodes (11): ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold(), save_weights(), validate_fuzzy_threshold() (+3 more)

### Community 100 - "unique_solution_indices"
Cohesion: 0.12
Nodes (13): build_alternatives_recovery_prompt(), add_values(), build_idea_selection(), count_unique_solutions(), _dedup_tokens(), is_duplicate_solution(), merge_alternative_ideas(), _normalize_dedup_text() (+5 more)

### Community 101 - "._build_method_card"
Cohesion: 0.16
Nodes (5): _bullets(), _is_non_catalog_method(), _method_display_ref(), _plain_label(), _strip_model_ids()

### Community 102 - "triz_strategy.py"
Cohesion: 0.21
Nodes (7): matches_purpose(), matrix_cell(), matrix_pair(), permission_question(), principle_text(), shortlist(), stems()

### Community 103 - "._ai_ui_active"
Cohesion: 0.14
Nodes (3): boolean_box(), missing_questions(), Question

### Community 104 - "main.py"
Cohesion: 0.06
Nodes (16): Skip, normalized_fact(), delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), workbook_scenario_questions(), evidence() (+8 more)

### Community 107 - "run_critique_stage"
Cohesion: 0.13
Nodes (21): build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt(), build_local_critique_prompt(), build_selection_prompt(), _compact_analysis_brief(), _feasibility_prompt_block() (+13 more)

### Community 108 - "YesNoRunner"
Cohesion: 0.22
Nodes (3): _ids_from_prompt(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "test_local_ai_audit_flow.py"
Cohesion: 0.23
Nodes (9): _app_item(), _contexts_from_prompt(), _prompt_ids(), _run_worker(), test_worker_audit_rejects_initial_then_targeted_alternative_passes_same_pipeline(), test_worker_audit_targeted_search_cancellation_and_error(), test_worker_audit_targeted_search_empty_keeps_partial_honest(), test_worker_audit_targeted_search_respects_max_methods() (+1 more)

### Community 110 - "test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers"
Cohesion: 0.17
Nodes (4): EmptyCatalogIdeaRunner, MultiRoundRunner, test_worker_dynamic_rounds_dedupe_max_five_and_prior_answers(), test_worker_empty_catalog_model_idea_edits_priority_and_no_questions()

### Community 111 - "LLMProvider"
Cohesion: 0.09
Nodes (9): LLMProvider, RuntimeStatus, LocalAIRuntime, test_availability_missing_components_is_explicit(), ready_job_dir_name(), test_cloud_worker_resource_check_skips_llama_gguf_and_cuda(), test_cloud_worker_session_keeps_flow_and_no_secret_leak(), test_provider_check_session_success_error_and_cancel() (+1 more)

### Community 112 - "FakeBackend"
Cohesion: 0.12
Nodes (18): ClarificationMethod, make_analysis(), test_result_ui_shows_honest_alternatives_status(), _card_text(), _result_with_three_statuses(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected(), FakeBackend (+10 more)

### Community 113 - "json"
Cohesion: 0.09
Nodes (9): main(), normalize(), _configure_stdio(), emit_model(), main(), _message_id(), _parse_error_detail(), ProviderCheckSession (+1 more)

### Community 114 - "pytest"
Cohesion: 0.40
Nodes (7): test_gui_fuzzy_threshold_survives_reopening(), test_gui_threshold_survives_reopening(), test_invalid_fuzzy_threshold_rejected(), test_invalid_threshold_rejected(), test_invalid_weights_are_rejected(), test_storage_is_validated_and_preserves_previous_values(), test_threshold_storage_is_validated()

### Community 115 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 117 - "infrastructure/local_ai.py"
Cohesion: 0.13
Nodes (13): AnswerGroup, AnswerItem, AnswersRequest, CancelledMessage, CancelRequest, ContinueRequest, ContractModel, ProviderCheckRequest (+5 more)

### Community 118 - "LLMError"
Cohesion: 0.12
Nodes (5): LLMError, merge_repeated_retrieval_pool(), PipelineError, _run_cancellable_process(), _stop_process()

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.07
Nodes (25): DictionaryButton, DictionaryJob, LexicalAlias, ProductionRule, apply_dictionary(), DictionaryPlan, _flag(), load_aliases() (+17 more)

### Community 122 - "pathlib"
Cohesion: 0.09
Nodes (5): FakeProcedureRunner, _fake_default_runner(), main(), test_full_startup_initializes_isolated_database(), test_select_transformation_instead_of_foreign_example()

## Knowledge Gaps
- **1 isolated node(s):** `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 807 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `analyze`, `Background`, `test_field_cases.py`, `LocalAITab`, `test_evaluation.py`, `test_effects.py`, `database.py`, `._ai_ui_active`, `._render_results`, `create_database_engine`, `FakeBackend`, `rank`, `settings.py`, `._ai_ui_active`, `main.py`, `.analyze_task`, `.__init__`, `FakeBackend`, `pytest`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Are the 72 inferred relationships involving `MainWindow` (e.g. with `Background` and `LocalAITab`) actually correct?**
  _`MainWindow` has 72 INFERRED edges - model-reasoned connections that need verification._
- **What connects `triz-dss` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `LocalAIWorkerProcess` be split into smaller, more focused modules?**
  _Cohesion score 0.09200603318250378 - nodes in this community are weakly interconnected._
- **Why does `Журнал работ` connect `seed_parameters` to `DEVELOPMENT_PLAN.md`, `text.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `LocalAITab` (e.g. with `MainWindow` and `test_result_ui_shows_honest_alternatives_status()`) actually correct?**
  _`LocalAITab` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Should `seed_parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.03508771929824561 - nodes in this community are weakly interconnected._