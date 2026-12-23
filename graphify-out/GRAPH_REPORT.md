# Graph Report - Trizz  (2026-12-23)

## Corpus Check
- 188 files · ~345,104 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .cmd 1)

## Summary
- 2855 nodes · 8650 edges · 124 communities (91 shown, 33 thin omitted)
- Extraction: 80% EXTRACTED · 20% INFERRED · 0% AMBIGUOUS · INFERRED: 1725 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7e31bc4d`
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
- Requirement
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- analyze
- application/local_ai.py
- domains.py
- triz-dss
- QDialog
- infrastructure/models.py
- test_local_ai_feasibility_ui.py
- text.py
- synthesis.py
- test_startup.py
- text.py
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
- ConstraintStatus
- xlsx_dictionary.py
- rule_dialog.py
- FactCard
- .__init__
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- AnalysisSession
- TypedAnswer
- PrincipleDialog
- ._render_results
- database.py
- triz_search.py
- apply_overrides
- StageMeta
- test_db_errors.py
- .evaluate_solution
- feasibility.py
- test_selection.py
- evaluate
- triz_api_runner.py
- triz_pipeline.py
- FakeBackend
- workflow.py
- run_pipeline
- rank
- load_workbook_lexicon
- LlamaCliRunner
- ClarificationMessage
- test_constructions.py
- infrastructure/models.py
- FakeResponse
- question_key
- test_local_ai_question_filter.py
- main.py
- ._execute
- test_db_errors.py
- TRIZ DSS
- ._ai_ui_active
- rule_editor.py
- 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»
- .__init__
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- pathlib
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- RuleRepository
- test_provider_check_session_success_error_and_cancel
- make_result
- audit_workbook_duplicates.py
- start.sh
- ui/local_ai.py
- LLMError
- xlsx_dictionary.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 149 edges
2. `LocalAITab` - 106 edges
3. `Журнал работ` - 95 edges
4. `create_database_engine()` - 73 edges
5. `analyze()` - 71 edges
6. `solve()` - 71 edges
7. `migrate()` - 69 edges
8. `LocalAIWorkerProcess` - 63 edges
9. `ErrorMessage` - 58 edges
10. `WorkerSession` - 54 edges

## Surprising Connections (you probably didn't know these)
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI` --references--> `rank()`  [INFERRED]
  DEVELOPMENT_PLAN.md → src/triz_dss/engine/ranking.py
- `ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно)` --references--> `rank()`  [INFERRED]
  README.md → src/triz_dss/engine/ranking.py
- `1.1. Основные ограничения` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (124 total, 33 thin omitted)

### Community 0 - "load_workbook_lexicon"
Cohesion: 0.08
Nodes (15): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LocalAIStartError, LocalAIRuntime, LocalAIWorkerProcess, _missing_key_message(), _short(), make_result_message(), make_runtime() (+7 more)

### Community 1 - "Журнал работ"
Cohesion: 0.03
Nodes (76): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+68 more)

### Community 2 - "matrix_review.py"
Cohesion: 0.15
Nodes (18): FakeOpener, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data(), test_deepseek_runner_uses_own_endpoint_key_and_model() (+10 more)

### Community 3 - "create_database_engine"
Cohesion: 0.15
Nodes (23): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+15 more)

### Community 4 - "re"
Cohesion: 0.13
Nodes (14): _split_edit_list(), Contradiction, _compiled(), Construction, detect_custom(), _append_unique(), detect_causal(), detect_general() (+6 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.23
Nodes (9): ConstructionDialog, create_construction(), delete_construction(), _ensure_unique(), list_constructions(), load_constructions(), update_construction(), LanguageConstruction (+1 more)

### Community 6 - "test_evaluation.py"
Cohesion: 0.06
Nodes (18): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+10 more)

### Community 7 - "matching.py"
Cohesion: 0.14
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "Requirement"
Cohesion: 0.07
Nodes (16): 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, AnswerGroup, catalog_extras(), check_resources(), _configure_stdio(), emit_model(), _limit_list() (+8 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.04
Nodes (45): Eval на всех 40 примерах до/после, RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Адаптер и отдельная проверка, Аудит базы, Границы, Датасет (`tools/triz_dataset.py`), Запуск, Запуск и параметры (+37 more)

### Community 10 - "analyze"
Cohesion: 0.13
Nodes (16): Constraint, analyze(), _known_objects(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+8 more)

### Community 11 - "application/local_ai.py"
Cohesion: 0.07
Nodes (32): ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, AnalysisPayload, AnalyzeRequest, AnswerItem, AnswersRequest (+24 more)

### Community 14 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 19 - "QDialog"
Cohesion: 0.16
Nodes (3): Background, _Job, _Signals

### Community 20 - "infrastructure/models.py"
Cohesion: 0.18
Nodes (8): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods(), test_worker_one_card_expands_to_multiple_distinct_results_and_keeps_order()

### Community 21 - "test_local_ai_feasibility_ui.py"
Cohesion: 0.46
Nodes (5): _card_text(), _result_with_three_statuses(), test_summary_resolves_only_local_references_and_preserves_no_audit(), test_ui_headers_colors_evidence_rejected_and_manual_override(), test_ui_honest_state_when_all_solutions_rejected()

### Community 22 - "text.py"
Cohesion: 0.12
Nodes (31): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+23 more)

### Community 23 - "synthesis.py"
Cohesion: 0.17
Nodes (20): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_contract_metadata_limits_for_recovery(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog() (+12 more)

### Community 24 - "test_startup.py"
Cohesion: 0.13
Nodes (17): ConstraintStatus, Truth, _limit(), scores_for(), validate_scores(), verified_checks(), check_constraints(), ConstraintCheck (+9 more)

### Community 25 - "text.py"
Cohesion: 0.11
Nodes (15): _clause_start(), _morphology(), _negated_before(), _negated_token_indices(), _positive_text(), _sentence_end(), _sentence_with(), split_sentences() (+7 more)

### Community 26 - "run_critique_stage"
Cohesion: 0.17
Nodes (18): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_application_payload(), parse_applications_partial(), run_application_stage() (+10 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.11
Nodes (19): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+11 more)

### Community 28 - "domain/models.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 29 - "sqlalchemy"
Cohesion: 0.07
Nodes (17): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+9 more)

### Community 30 - "normalized_fact"
Cohesion: 0.12
Nodes (4): _clean_str(), _clean_str_list(), MethodResult, make_methods()

### Community 31 - "Архитектурные решения"
Cohesion: 0.09
Nodes (22): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+14 more)

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22, 7. Редактор базы знаний — ТЗ § 18–19 (+5 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 36 - "MainWindow"
Cohesion: 0.09
Nodes (33): MainWindow, test_effects_from_knowledge_tab(), test_dialog_filters_then_restores_and_resets(), edit(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch() (+25 more)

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
Cohesion: 0.40
Nodes (4): Dictionary, Domains, Импорт словаря Excel, Связанные сценарии Part 01

### Community 48 - "10. База знаний ТРИЗ"
Cohesion: 0.67
Nodes (3): 10.1. Изобретательские приёмы, 10.2. Матрица противоречий Альтшуллера, 10. База знаний ТРИЗ

### Community 57 - "main.py"
Cohesion: 0.23
Nodes (14): ErrorMessage, ResultMessage, _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow() (+6 more)

### Community 58 - "PrincipleDialog"
Cohesion: 0.09
Nodes (5): _clear_layout(), _is_non_catalog_method(), LocalAITab, _plain_label(), _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.11
Nodes (17): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+9 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.10
Nodes (18): LLMProvider, LocalAIStage, RuntimeStatus, StageState, CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider() (+10 more)

### Community 61 - "sqlalchemy_orm"
Cohesion: 0.09
Nodes (9): test_invalid_tokens(), data(), make_book(), test_bad_row_rejected_before_writes(), conditions(), test_question_branch_correction(), test_reimport_enriches_details_without_overwriting_existing_data(), test_scenario_prompts_ignore_controlled_fact_case() (+1 more)

### Community 62 - "ConstraintStatus"
Cohesion: 0.10
Nodes (14): 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг, build_answer_summary(), build_method_ratings(), ConstraintStatus, determine_winner(), explain_audit_refs(), MethodRating, _rating_group() (+6 more)

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (10): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_invalid_catalog() (+2 more)

### Community 65 - "FactCard"
Cohesion: 0.09
Nodes (22): textual_requirements(), solve(), test_bad_inputs_and_unscored_options(), test_eight_scores_are_local_and_reweightable(), test_measured_effect_has_priority(), test_word_answers_are_local_explained_and_overridden_by_measurements(), test_dedup_and_block(), test_explicit_equivalence_and_general_text() (+14 more)

### Community 66 - ".__init__"
Cohesion: 0.21
Nodes (6): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry()

### Community 67 - "QWidget"
Cohesion: 0.10
Nodes (20): quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity, test_hard_soft_and_numeric_requirements() (+12 more)

### Community 68 - "Альтернативные решения для 200 сценариев"
Cohesion: 0.50
Nodes (3): Альтернативные решения для 200 сценариев, Когда появляется второй вариант, Структура данных

### Community 69 - "Any"
Cohesion: 0.15
Nodes (36): ConvertTo-ValidatedAsset(), Find-OomInLog(), Invoke-LlamaMode(), Read-HfModelMeta(), Read-LlamaCudaMeta(), Resolve-LlamaCudaRelease(), Assert-InsideAiRoot(), Ensure-Directory() (+28 more)

### Community 70 - "AnalysisSession"
Cohesion: 0.18
Nodes (13): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, FactMeta, _engineering_context(), _extract_change(), _extract_characteristics(), _extract_components() (+5 more)

### Community 71 - "TypedAnswer"
Cohesion: 0.13
Nodes (27): _answer_loss(), _attach_lora(), build_epoch_order(), build_parser(), _cuda_memory_mib(), download_model(), _environment_info(), epoch_seed() (+19 more)

### Community 72 - "PrincipleDialog"
Cohesion: 0.20
Nodes (5): PrincipleReference, seed_principle_references(), PrincipleDialog, test_principle_dialog_saves_user_description(), test_sourced_descriptions_preserve_user_data()

### Community 74 - "._render_results"
Cohesion: 0.22
Nodes (3): Дополнение (22.12.2026): метки и изоляция режимов, test_limits_priority_and_unknown(), test_zero_weights_clear_view_and_restore_from_saved_result()

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "triz_search.py"
Cohesion: 0.06
Nodes (47): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+39 more)

### Community 77 - "apply_overrides"
Cohesion: 0.08
Nodes (36): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+28 more)

### Community 78 - "StageMeta"
Cohesion: 0.19
Nodes (7): Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, StageMeta, build_idea_recovery_prompt(), is_empty_selection_failure(), run_idea_recovery_stage(), validate_idea_recovery()

### Community 79 - "test_db_errors.py"
Cohesion: 0.09
Nodes (48): create_database_engine(), data_directory(), migrate(), seed_domains(), load_expert_knowledge(), seed_expert_knowledge(), applicable_questions(), create_rule() (+40 more)

### Community 81 - "feasibility.py"
Cohesion: 0.05
Nodes (87): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+79 more)

### Community 82 - "test_selection.py"
Cohesion: 0.13
Nodes (11): assess_principles(), PrincipleAssessment, reassess(), SelectionTests, assessment(), test_domain_and_facts_alone_do_not_accept(), test_domain_facts_and_rules_are_combined(), test_domain_mismatch_is_zero_and_rule_false_is_zero() (+3 more)

### Community 83 - "evaluate"
Cohesion: 0.20
Nodes (6): evaluate(), infer(), InferenceResult, invert(), leaves(), RuleTests

### Community 84 - "triz_api_runner.py"
Cohesion: 0.11
Nodes (7): _build_opener(), clean_prompt(), _clean_session_id(), _http_error_message(), _network_error_message(), _NoRedirectHandler, _validate_endpoint()

### Community 85 - "triz_pipeline.py"
Cohesion: 0.09
Nodes (42): 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, build_analysis_prompt(), _build_feasibility_contexts(), build_selection_recovery_prompt(), _bullets(), _check_forbidden(), _clean_str(), _compact_feasibility_context_prompt() (+34 more)

### Community 86 - "FakeBackend"
Cohesion: 0.16
Nodes (18): make_clarification(), FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_one_at_a_time_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown() (+10 more)

### Community 87 - "workflow.py"
Cohesion: 0.17
Nodes (19): Rule, normalized_fact(), clean(), context(), identity(), normalized(), render(), block() (+11 more)

### Community 88 - "run_pipeline"
Cohesion: 0.12
Nodes (20): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), Протокол worker и поток стадий, Файлы и архитектура, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, format_answers(), build_selection_prompt(), isolated_env() (+12 more)

### Community 89 - "rank"
Cohesion: 0.13
Nodes (15): Приёмка и доказательства, 27. Критерии приёмки, rank(), Rating, compatible_pairs(), Recommendation, reweight(), _solution_order() (+7 more)

### Community 90 - "load_workbook_lexicon"
Cohesion: 0.29
Nodes (6): load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed(), test_negated_workbook_object_is_not_assumed(), test_workbook_lexicon_domain_is_case_insensitive(), test_workbook_matches_extract_object_and_goal_without_confirming_rule()

### Community 91 - "LlamaCliRunner"
Cohesion: 0.08
Nodes (16): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), estimate_tokens_conservative(), format_overflow_message(), overflow_error_for() (+8 more)

### Community 92 - "ClarificationMessage"
Cohesion: 0.20
Nodes (9): ClarificationMessage, DedupRunner, _ids_from_prompt(), _run_session(), test_mount_once_across_methods_and_reselection(), test_prioritize_shared_first_question_without_repeating_it(), test_worker_question_state_resets_for_new_task_and_stops_without_more_questions(), test_worker_remembers_asked_after_unknown_and_yes_and_shows_next_unique() (+1 more)

### Community 93 - "test_constructions.py"
Cohesion: 0.22
Nodes (4): validate_construction(), test_custom_construction_detects_potential_conflict(), test_invalid_templates_are_rejected(), test_unknown_kind_is_rejected()

### Community 94 - "infrastructure/models.py"
Cohesion: 0.10
Nodes (20): validate_text(), EvaluationDialog, _refresh_metric(), Base, Principle, ProductionRule, SolutionTemplate, create_template() (+12 more)

### Community 96 - "question_key"
Cohesion: 0.19
Nodes (11): question_key(), canonical_question_key(), _installation_intent(), _normalize_text(), question_tokens(), questions_equivalent(), _stem(), test_external_instrument_installation_in_current_task() (+3 more)

### Community 98 - "test_local_ai_question_filter.py"
Cohesion: 0.27
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 99 - "main.py"
Cohesion: 0.08
Nodes (23): Skip, apply_overrides(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold(), save_threshold() (+15 more)

### Community 100 - "._execute"
Cohesion: 0.16
Nodes (12): cards_by_id(), has_user_answers(), _tokens_suffix(), analysis_stage(), retrieval_stage(), selection_stage(), build_alternatives_recovery_prompt(), add_values() (+4 more)

### Community 101 - "test_db_errors.py"
Cohesion: 0.43
Nodes (4): _fail(), test_analysis_reports_db_error_instead_of_raising(), test_refresh_domains_falls_back_to_builtin_terms(), test_solutions_report_db_error_instead_of_raising()

### Community 102 - "TRIZ DSS"
Cohesion: 0.33
Nodes (6): TRIZ DSS, ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Справочник физических эффектов, Установка и запуск

### Community 103 - "._ai_ui_active"
Cohesion: 0.12
Nodes (3): boolean_box(), missing_questions(), Question

### Community 104 - "rule_editor.py"
Cohesion: 0.13
Nodes (5): delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled(), RuleDialog

### Community 107 - "22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов"
Cohesion: 0.10
Nodes (26): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Дополнение (22.12.2026): пакетные application/critique и частичный успех, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Поведение и границы, Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, FeasibilityContext (+18 more)

### Community 108 - "pathlib"
Cohesion: 0.10
Nodes (7): FakeProcedureRunner, _fake_default_runner(), test_cloud_worker_session_keeps_flow_and_no_secret_leak(), _ids_from_prompt(), test_format_answers_yes_no_and_skip_semantics(), test_worker_yes_no_skip_answers_reach_all_repeated_prompts(), YesNoRunner

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 112 - "make_result"
Cohesion: 0.10
Nodes (24): ClarificationMethod, LocalAIResult, make_analysis(), make_result(), test_result_ui_shows_honest_alternatives_status(), test_contract_rejects_extra_fields_and_model_scores(), test_validate_catalog_references_uses_catalog_only(), test_result_provider_and_offline_consistency() (+16 more)

### Community 117 - "ui/local_ai.py"
Cohesion: 0.12
Nodes (14): ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, apply_task_edits(), edits_prompt_text(), preliminary_scores_for(), PreliminaryEstimate, task_digest() (+6 more)

### Community 118 - "LLMError"
Cohesion: 0.12
Nodes (5): LLMError, merge_repeated_retrieval_pool(), PipelineError, _run_cancellable_process(), _stop_process()

### Community 120 - "xlsx_dictionary.py"
Cohesion: 0.08
Nodes (22): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+14 more)

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 876 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **33 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `MainWindow` to `analyze`, `QDialog`, `domain/models.py`, `PrincipleDialog`, `sqlalchemy_orm`, `xlsx_dictionary.py`, `._render_results`, `test_db_errors.py`, `.evaluate_solution`, `FakeBackend`, `workflow.py`, `rank`, `main.py`, `test_db_errors.py`, `._ai_ui_active`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `.__init__`, `make_result`, `ui/local_ai.py`, `xlsx_dictionary.py`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `TaskCard`) actually correct?**
  _`MainWindow` has 76 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `load_workbook_lexicon` be split into smaller, more focused modules?**
  _Cohesion score 0.07853107344632769 - nodes in this community are weakly interconnected._
- **Why does `LocalAITab` connect `PrincipleDialog` to `load_workbook_lexicon`, `Requirement`, `application/local_ai.py`, `test_local_ai_feasibility_ui.py`, `normalized_fact`, `MainWindow`, `Инструкции для работы над TRIZ DSS`, `main.py`, `domain_repository.py`, `ConstraintStatus`, `feasibility.py`, `FakeBackend`, `ClarificationMessage`, `main.py`, `22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ»`, `.__init__`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `make_result`, `ui/local_ai.py`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 53 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 53 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.02631578947368421 - nodes in this community are weakly interconnected._