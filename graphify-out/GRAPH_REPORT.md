# Graph Report - Trizz  (2026-12-24)

## Corpus Check
- 243 files · ~877,943 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: .ttl 5, (none) 1, .cmd 1)

## Summary
- 3746 nodes · 11351 edges · 162 communities (116 shown, 46 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 1870 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `dab1c945`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ._execute
- Журнал работ
- test_local_ai_selection_recovery.py
- create_database_engine
- re
- construction_dialog.py
- test_local_ai_live_qwen.py
- matching.py
- main.py
- Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI
- test_local_ai_alternatives.py
- test_xlsx_dictionary.py
- os
- knowledge_catalog.py
- triz_dss/__init__.py
- triz-dss
- QDialog
- LLMProvider
- apply_overrides
- text.py
- ErrorMessage
- .task_changed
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
- infrastructure/local_ai.py
- .__init__
- pytest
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
- ui/local_ai.py
- 12 декабря 2026 — оценка решений по § 14–16
- Шаблон следующей записи
- 15. Многокритериальное ранжирование решений
- 1. Общие сведения
- 3. Архитектура приложения
- Архитектурные решения
- LocalAITab
- Engine
- domain_repository.py
- make_result
- QuestionFilterRunner
- xlsx_dictionary.py
- TypedAnswer
- solve
- Any
- QWidget
- Альтернативные решения для 200 сценариев
- Any
- MainWindow
- TypedAnswer
- 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов
- typing
- .__init__
- database.py
- json
- apply_overrides
- analyze
- Principle
- run_pipeline
- feasibility.py
- LocalAIWorkerProcess
- ClarificationState
- Event
- triz_pipeline.py
- FakeBackend
- ._ai_ui_active
- Path
- test_engine.py
- ApiChatRunner
- LlamaCliRunner
- ErrorMessage
- RuntimeError
- standards.py
- knowledge_search.py
- RuntimeStatus
- HardwareReport
- extract_json_object
- create_database_engine
- classes
- argparse
- TRIZ DSS
- triz_strategy.py
- domains.py
- QWidget
- test_task_model_and_standards.py
- run_critique_stage
- run_selection_stage
- Проверка рекомендаций TRIZ DSS · 19 декабря 2026
- test_local_ai_worker_search.py
- _network_error_message
- verify_matrix_supplement.py
- math
- start.sh
- fixture
- apply_overrides
- WorkerSession
- Пилот Qwen3-8B на RTX 4060 (CUDA) — 21.12.2026
- .analyze_task
- json
- ._process
- Engine
- QDialog
- _parse_error_detail
- SortableNumberItem
- ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)
- EmptyCatalogIdeaRunner
- Exception
- analyze
- Рассмотрение потенциальных дубликатов знаний (24.12.2026)
- Any
- engineering_functions.py
- StageMeta
- Request
- GRAPHIFY.md
- json
- ._provider
- knowledge_pack.py
- test_triz_reselection_pipeline.py
- FactCard
- test_triz_selection_filter.py
- test_hardware.py
- _run_worker
- .evaluate_solution
- conftest.py

## God Nodes (most connected - your core abstractions)
1. `MainWindow` - 175 edges
2. `Журнал работ` - 121 edges
3. `LocalAITab` - 117 edges
4. `analyze()` - 81 edges
5. `LLMProvider` - 75 edges
6. `create_database_engine()` - 75 edges
7. `solve()` - 71 edges
8. `migrate()` - 70 edges
9. `LocalAIWorkerProcess` - 68 edges
10. `ErrorMessage` - 59 edges

## Surprising Connections (you probably didn't know these)
- `22.12.2026 — Инструкция по моделям локального ИИ в README` --references--> `_status_reason_from_checks()`  [INFERRED]
  docs/PROGRESS.md → src/triz_dss/application/feasibility.py
- `ADR-026. Локальное сохранение ключей облачных провайдеров и автоподстановка (23.12.2026)` --references--> `CredentialStore`  [INFERRED]
  docs/ARCHITECTURE_DECISIONS.md → src/triz_dss/infrastructure/credentials.py
- `Официальные адреса, модели и условия (сверено 22.12.2026)` --references--> `PipelineCancelled`  [INFERRED]
  docs/LOCAL_AI.md → tools/triz_pipeline.py
- `Текущий результат дедупликации (после чистки метаданных функций)` --references--> `find_duplicates()`  [INFERRED]
  docs/DEDUP_REVIEW.md → src/triz_dss/infrastructure/knowledge_dedup.py
- `19.4. Настройки` --references--> `rank()`  [INFERRED]
  docs/SPECIFICATION.md → src/triz_dss/engine/ranking.py

## Import Cycles
- None detected.

## Communities (162 total, 46 thin omitted)

### Community 0 - "._execute"
Cohesion: 0.12
Nodes (23): Дополнение (22.12.2026): бюджет контекста, preflight и обязательный живой Qwen, Дополнение (22.12.2026): компактный selection и ограниченный recovery одной идеи, Дополнение (22.12.2026): несколько разных вариантов и явная проверка запретов, Единый ИИ-сценарий по умолчанию, карточка задачи, раунды, идеи и предварительные оценки (22.12.2026), Проверки и ограничения, 22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов, build_alternatives_recovery_prompt(), add_values() (+15 more)

### Community 1 - "Журнал работ"
Cohesion: 0.02
Nodes (90): 10 декабря 2026 — Graphify и числовые величины, 10 декабря 2026 — анализ направления цели и новая задача, 10 декабря 2026 — документация проекта, 10 декабря 2026 — дополнительные экспертные гипотезы, 10 декабря 2026 — локальное хранилище и проверки, 10 декабря 2026 — настройка весов и пересчёт, 10 декабря 2026 — начало реализации, 10 декабря 2026 — начальная классификация областей (+82 more)

### Community 2 - "test_local_ai_selection_recovery.py"
Cohesion: 0.18
Nodes (19): _analysis(), cards_by_id(), _ids_from_prompt(), _issued(), RecoveryRunner, _run_worker(), test_pipeline_accepts_minimal_idea_with_nonempty_catalog(), test_pipeline_invented_id_error_is_safe_and_not_empty_fallback() (+11 more)

### Community 3 - "create_database_engine"
Cohesion: 0.10
Nodes (28): import_matrix(), lookup_matrix(), MatrixEntry, _coordinate(), _Review, _Revision, seed_classical_matrix(), KnowledgeSource (+20 more)

### Community 4 - "re"
Cohesion: 0.19
Nodes (9): Contradiction, _append_unique(), detect_causal(), detect_general(), detect_physical(), detect_requirements(), _separation(), negated_after() (+1 more)

### Community 5 - "construction_dialog.py"
Cohesion: 0.12
Nodes (17): ConstructionDialog, _compiled(), Construction, detect_custom(), validate_construction(), create_construction(), delete_construction(), _ensure_unique() (+9 more)

### Community 6 - "test_local_ai_live_qwen.py"
Cohesion: 0.08
Nodes (15): _linux_snapshot_processes(), _linux_working_set_bytes(), _live_env(), _LiveSampler, _PROCESS_MEMORY_COUNTERS, _PROCESSENTRY32W, _snapshot_processes(), test_live_qwen_worker_tube_with_continue_finish_true() (+7 more)

### Community 7 - "matching.py"
Cohesion: 0.12
Nodes (13): find_term(), _fuzzy_position(), normalize_text(), _phrase_pattern(), _position(), source_fragment(), TermMatch, variants() (+5 more)

### Community 8 - "main.py"
Cohesion: 0.05
Nodes (17): Skip, normalized_fact(), data_directory(), applicable_questions(), delete_rule(), enabled_fact_questions(), _question_rules(), set_rule_enabled() (+9 more)

### Community 9 - "Локальный ИИ: пилоты вне продукта и опциональная вкладка GUI"
Cohesion: 0.11
Nodes (19): Eval на всех 40 примерах до/после, Адаптер и отдельная проверка, Границы, Единый слой знаний для RAG и датасета (23.12.2026), Запуск, Изменения инструмента, Источники и проверка, Команды для повтора облачных мок-тестов (+11 more)

### Community 10 - "test_local_ai_alternatives.py"
Cohesion: 0.17
Nodes (9): AlternativesRunner, _ids_from_prompt(), _run_worker_with_answer(), test_result_ui_shows_honest_alternatives_status(), test_worker_expansion_absent_or_failed_keeps_main_result_with_honest_status(), test_worker_expansion_cancellation_is_not_swallowed(), test_worker_expansion_deduplicates_names_descriptions_and_steps(), test_worker_expansion_respects_max_methods() (+1 more)

### Community 11 - "test_xlsx_dictionary.py"
Cohesion: 0.46
Nodes (5): run(), test_field_conditions(), test_field_variant_requires_extra_confirmation(), test_no_exhaust(), test_unrelated_questions()

### Community 13 - "os"
Cohesion: 0.29
Nodes (9): load_preferences(), Preferences, preferences_path(), save_analysis_mode(), save_local_cpu_mode(), save_preferences(), _valid_mode(), test_preferences_roundtrip_and_permissions() (+1 more)

### Community 14 - "knowledge_catalog.py"
Cohesion: 0.19
Nodes (23): _add_function_metadata(), _apply_db_overlay(), _apply_effect_enrichments(), _apply_principle_enrichments(), _as_text_list(), build_cards(), build_static_cards(), _build_static_cards_impl() (+15 more)

### Community 16 - "triz_dss/__init__.py"
Cohesion: 0.10
Nodes (30): _add_alias(), _add_link(), apply_package(), backup_database(), _base_cards(), _history(), ImportPreview, knowledge_statistics() (+22 more)

### Community 19 - "QDialog"
Cohesion: 0.15
Nodes (3): Background, _Job, _Signals

### Community 20 - "LLMProvider"
Cohesion: 0.12
Nodes (13): 23.12.2026 — Сохранение ключей облачных провайдеров и автоподстановка, LLMProvider, _all_provider_value(), credentials_path(), CredentialStore, _provider_value(), FakeBackend, _select_provider() (+5 more)

### Community 21 - "apply_overrides"
Cohesion: 0.15
Nodes (15): AccelerationCapability, BackendContext, _cuda_artifacts_present(), _default_paths(), detect_hardware(), _detect_ram_mb(), _discover_project_root(), _driver_ok() (+7 more)

### Community 22 - "text.py"
Cohesion: 0.11
Nodes (34): AnswerChoice, _app_item(), BatchRunner, _crit_item(), _mixed_selection(), _prompt_ids(), _run_worker(), _select_idea() (+26 more)

### Community 23 - "ErrorMessage"
Cohesion: 0.23
Nodes (12): _capture_messages(), _ids_from_prompt(), ReselectionRunner, _run_session(), test_worker_primary_empty_selection_is_clear_error_not_fallback(), test_worker_primary_open_question_gets_corrective_retry_in_gui_flow(), test_worker_repeated_open_question_filtered_without_retry_or_fallback(), test_worker_repeated_selection_api_error_is_not_replaced_by_fallback() (+4 more)

### Community 25 - "test_local_ai_providers.py"
Cohesion: 0.06
Nodes (36): FakeOpener, FakeResponse, _header(), _http_error(), _ok_payload(), ready_job_dir_name(), test_application_env_keys_are_provider_specific(), test_check_connection_sends_minimal_request_without_user_data() (+28 more)

### Community 26 - "test_local_ai_worker_search.py"
Cohesion: 0.08
Nodes (24): ADR-036. Формализованная модель задачи, маршрутизатор ТРИЗ, стандарты WUMM, уровни зрелости, поиск и управление контекстом (24.12.2026), Обновление 24.12.2026 — автономное ядро, уточнения 5+2, Context Manager и поиск, Сбор данных из ранее отклонённых источников (24.12.2026), 23 пункта отчёта, Итоговый отчёт: модернизация TRIZ DSS (24.12.2026), Сравнительная таблица состояний, 24.12.2026 — Модернизация ядра ТРИЗ, знаний, поиска, контекста и отчёт, BudgetConfig (+16 more)

### Community 27 - "Техническое задание на разработку TRIZ DSS"
Cohesion: 0.10
Nodes (20): 11. Машина логического вывода, 12. Гибридный алгоритм подбора приёмов, 13. Модуль формирования решений, 14. Проверка ограничений, 16. Модуль объяснения решений, 17. Структура базы данных, 18. Редактор базы знаний, 20. Начальное наполнение базы знаний (+12 more)

### Community 28 - "workbook_lexicon.py"
Cohesion: 0.14
Nodes (11): tokenize(), _lemmas(), match_workbook_lexicon(), _negated_after(), _preceded_by_negation(), load_workbook_lexicon(), test_ambiguous_objects_are_not_guessed(), test_negated_goal_is_not_assumed() (+3 more)

### Community 29 - "sqlalchemy"
Cohesion: 0.07
Nodes (18): upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), upgrade(), _conditions(), downgrade() (+10 more)

### Community 31 - "RuntimeStatus"
Cohesion: 0.09
Nodes (5): 23.12.2026 — комплексная доработка UX/UI, аппаратного выбора режима и промптов, BackgroundTask, _Runnable, _Signals, KnowledgeManagerDialog

### Community 33 - "План разработки TRIZ DSS"
Cohesion: 0.15
Nodes (13): 0. Документация для старта, 10. Модернизация 24.12.2026: знания, автономное ядро, поиск, контекст, UX и отчёт — ADR-036, 1. Подготовка проекта — ТЗ § 2–4, 26, 2. База знаний — ТЗ § 10, 17, 20, 3. Анализ текста — ТЗ § 6–8, 4. Экспертное ядро — ТЗ § 9–12, 5. Формирование решений — ТЗ § 13–16, 6. Интерфейс — ТЗ § 19, 21–22 (+5 more)

### Community 34 - "26. Этапы разработки"
Cohesion: 0.20
Nodes (10): 26. Этапы разработки, Этап 1. Подготовка проекта, Этап 2. База знаний, Этап 3. Анализ текста, Этап 4. Экспертное ядро, Этап 5. Формирование решений, Этап 6. Интерфейс, Этап 7. Редактор базы знаний (+2 more)

### Community 35 - "infrastructure/local_ai.py"
Cohesion: 0.09
Nodes (32): 8.2. Локальный ИИ: пилоты и ИИ-сценарий GUI, ADR-024. Опциональная отправка в OpenCode Go и DeepSeek из вкладки «Локальный ИИ» (22.12.2026), ADR-027. Загрузка доступных моделей провайдера и выбор конкретной модели (23.12.2026), Проверки облачного режима, Режим, ключ и проверка подключения, 22.12.2026 — Облачный режим вкладки «Локальный ИИ»: OpenCode Go и DeepSeek, 23.12.2026 — Загрузка доступных моделей провайдера и выбор конкретной модели, AnalyzeRequest (+24 more)

### Community 37 - "pytest"
Cohesion: 0.10
Nodes (29): assess_principles(), PrincipleAssessment, reassess(), ApplicationSetting, load_fuzzy_threshold(), load_threshold(), load_weights(), save_fuzzy_threshold() (+21 more)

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

### Community 49 - "ui/local_ai.py"
Cohesion: 0.06
Nodes (43): ADR-023. Опциональный локальный офлайн ИИ в GUI: RAG-worker, контроль фактов и рейтинг (21.12.2026), ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026), Изменения по файлам, Поведение и границы, Файлы и архитектура, Факты, ограничения и рейтинг в GUI, 22.12.2026 — Единый ИИ-сценарий по умолчанию: карточка задачи, динамические раунды, идеи модели, предварительные оценки, 22.12.2026 — Опциональная вкладка «Локальный ИИ» в GUI: Qwen3-8B RAG, контроль фактов и рейтинг (+35 more)

### Community 57 - "Архитектурные решения"
Cohesion: 0.08
Nodes (26): ADR-001: Автономный модульный монолит, ADR-002: Границы слоёв, ADR-003: Детерминированное экспертное ядро, ADR-004: Данные и происхождение знаний, ADR-005: Обновление стандартной матрицы без потери локальных правок, ADR-006: Сценарии из пользовательской книги, ADR-007: Предположения из пользовательского словаря, ADR-008: Измерения решений для числовых ограничений (+18 more)

### Community 58 - "LocalAITab"
Cohesion: 0.08
Nodes (7): MethodRating, _bullets(), _collapsible_detail(), _detail_tab(), LocalAITab, _strip_model_ids(), _task_card_lines()

### Community 59 - "Engine"
Cohesion: 0.12
Nodes (16): _app_item(), _cards(), _critique_payload(), _fake_llama_paths(), _prompt_ids(), _selection_item(), test_application_batch_split_and_single_compact_fallback_on_overflow(), __call__() (+8 more)

### Community 60 - "domain_repository.py"
Cohesion: 0.13
Nodes (18): CloudFakeBackend, _labels_text(), make_cloud_runtime(), _select_provider(), test_analysis_click_while_model_list_finishes_starts_cloud_after(), test_cloud_availability_does_not_require_llama_gguf_or_cuda(), test_cloud_gui_check_cancelled_without_result(), test_cloud_gui_env_fallback_provider_switch_and_offline_result() (+10 more)

### Community 61 - "make_result"
Cohesion: 0.09
Nodes (22): ClarificationMethod, LocalAIResult, StageMeta, make_analysis(), make_methods(), make_result(), test_contract_rejects_extra_fields_and_model_scores(), _card_text() (+14 more)

### Community 62 - "QuestionFilterRunner"
Cohesion: 0.29
Nodes (6): _ids_from_prompt(), QuestionFilterRunner, _run_session(), test_worker_all_bad_primary_retries_once_then_skips_waiting_with_note(), test_worker_mixed_questions_shows_only_usable_groups_and_keeps_all_methods(), test_worker_repeated_bad_questions_accepts_methods_without_retry()

### Community 63 - "xlsx_dictionary.py"
Cohesion: 0.10
Nodes (11): Catalog, Effect, load_catalog(), Original, EffectsDialog, _filter(), test_catalog_release_and_attribution(), test_effects_from_knowledge_tab() (+3 more)

### Community 65 - "solve"
Cohesion: 0.05
Nodes (66): ConstraintStatus, Rule, RuleRepository, Truth, _limit(), scores_for(), validate_scores(), verified_checks() (+58 more)

### Community 66 - "Any"
Cohesion: 0.09
Nodes (6): ApiChatRunner, clean_prompt(), _http_error_message(), _TruncatedResponse, _validate_endpoint(), LLMError

### Community 67 - "QWidget"
Cohesion: 0.11
Nodes (21): Measure, quantitative_requirements(), task_requirements(), Bound, _clause_start(), extract_quantities(), _negated_limit(), Quantity (+13 more)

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
Cohesion: 0.08
Nodes (29): test_dialog_filters_then_restores_and_resets(), edit(), test_user_measurement_filters_only_selected_solution_and_can_be_cleared(), test_solution_window_explains_unchecked_limits(), test_basic_clarification_clears_solution_scores(), test_limit_question_context(), test_missing_context_unlocks_and_closes_branch(), test_skipped_context_is_not_answered() (+21 more)

### Community 73 - "typing"
Cohesion: 0.06
Nodes (12): main(), test_analysis_keeps_ui_responsive_and_only_latest_request_wins(), delayed(), test_discard_running_solution(), test_server_from_input_to_explanation_and_weights(), test_worker_failure_allows_retry(), test_prioritize_shared_first_question_without_repeating_it(), MultiRoundRunner (+4 more)

### Community 74 - ".__init__"
Cohesion: 0.13
Nodes (21): _as_text_list(), build_task_model(), _classify(), _clean(), _derived_goal(), extract_explicit_facts(), _extract_general_action_goal(), _extract_propositions() (+13 more)

### Community 75 - "database.py"
Cohesion: 0.10
Nodes (16): cards(), FakeEmbedder, _issued_ids(), test_cli_missing_answers_file_returns_error(), test_embedding_text_prefixes_and_missing_model(), test_hybrid_search_fake_embedder_and_cache(), test_index_cache_invalidation_and_corruption(), test_lexical_search_uses_only_catalog_ids() (+8 more)

### Community 76 - "json"
Cohesion: 0.07
Nodes (42): check_answer(), _clean(), _context_contains(), _inverse_document_frequency(), _load_json(), load_knowledge(), load_principles(), main() (+34 more)

### Community 77 - "apply_overrides"
Cohesion: 0.07
Nodes (39): _load_context_module(), test_answer_reference_check_finds_base_ids_and_unknown(), test_knowledge_sources_load_without_optional_dependencies(), test_retrieval_returns_candidates_with_ids_not_confirmation(), test_retrieval_without_matches_marks_insufficient_data(), _context_module(), _dataset_module(), _load_module() (+31 more)

### Community 78 - "analyze"
Cohesion: 0.11
Nodes (23): ADR-014. Сопоставление фраз и происхождение фактов (14.12.2026), 14 декабря 2026 — анализ текста по §6–8, AnalysisSession, Constraint, FactMeta, _clause_start(), _engineering_context(), _extract_change() (+15 more)

### Community 79 - "Principle"
Cohesion: 0.07
Nodes (16): clean(), context(), render(), block(), fill(), validate_text(), EvaluationDialog, Principle (+8 more)

### Community 80 - "run_pipeline"
Cohesion: 0.09
Nodes (18): build_analysis_prompt(), isolated_env(), LlamaCliRunner, main(), PipelineCancelled, PipelineError, _prepare_run_dir(), retrieve_cards() (+10 more)

### Community 81 - "feasibility.py"
Cohesion: 0.07
Nodes (70): Дополнение (22.12.2026): универсальная проверка жёстких ограничений, 22.12.2026 — Отложенная проверка регрессии аудита, 22.12.2026 — Универсальная проверка жёстких ограничений и консервативный аудит применимости, _answer_polarity(), AnswerPolarity, build_feasibility_context(), add_card_list(), card_values() (+62 more)

### Community 82 - "LocalAIWorkerProcess"
Cohesion: 0.08
Nodes (16): 22.12.2026 — Исправлена кнопка «Проверить подключение» в облачном режиме, LocalAIStartError, LocalAIRuntime, LocalAIWorkerProcess, _missing_key_message(), resolve_api_key(), _short(), make_result_message() (+8 more)

### Community 83 - "ClarificationState"
Cohesion: 0.08
Nodes (21): ClarificationState, is_design_detail(), _norm(), _object_for_material(), _object_in_question(), parameter_key(), ParameterRecord, question_priority() (+13 more)

### Community 84 - "Event"
Cohesion: 0.14
Nodes (20): build_deterministic_analysis(), CandidateSolution, _catalog_card_candidate(), _clean_list(), _confirmed_fact_values(), _conflicts_with_model(), describe_candidate(), DeterministicAnalysis (+12 more)

### Community 85 - "triz_pipeline.py"
Cohesion: 0.12
Nodes (31): ADR-031. Явно указывать в решении применяемые приёмы ТРИЗ (23.12.2026), 23.12.2026 — В карточке решения показываются применённые приёмы ТРИЗ, _build_feasibility_contexts(), build_selection_recovery_prompt(), _check_forbidden(), _clean_str(), _extract_raw_item(), find_forbidden_keys() (+23 more)

### Community 86 - "FakeBackend"
Cohesion: 0.14
Nodes (19): make_clarification(), FakeBackend, _finish_with_answers(), _labels_text(), _set_spin(), _start_until_clarification(), test_clarification_shows_all_questions_at_once_yes_no_unknown_and_finish_early(), test_close_event_calls_local_ai_shutdown() (+11 more)

### Community 87 - "._ai_ui_active"
Cohesion: 0.15
Nodes (3): 22.12.2026 — Снятие технических меток некаталожных решений и изоляция ИИ/«Без ИИ», 23.12.2026 — Убран верхний баннер и служебная плашка статуса в итоговом ответе, NoticeLabel

### Community 88 - "Path"
Cohesion: 0.14
Nodes (12): 23.12.2026 — Уточнения по задаче: карточки по методам вместо сплошного списка, FakeBackend, _report(), test_ai_settings_are_grouped_and_show_hardware_warning(), test_clarification_questions_are_grouped_into_readable_cards(), test_configured_cloud_is_used_when_user_already_selected_it(), test_embedded_result_hides_status_strip_and_progress(), test_hardware_report_selects_default_mode_without_silent_cloud() (+4 more)

### Community 90 - "ApiChatRunner"
Cohesion: 0.18
Nodes (20): _as_text_list(), audit_catalog(), duplicate_groups(), audit_matrix(), build_cards(), card_prompt_text(), _clean(), _effect_text() (+12 more)

### Community 91 - "LlamaCliRunner"
Cohesion: 0.11
Nodes (12): 22.12.2026 — Бюджет контекста Qwen, preflight llama-tokenize, компактная локальная критика и живой тест, BudgetDecision, build_budget_decision(), ContextOverflowError, detect_context_overflow_output(), format_overflow_message(), overflow_error_for(), parse_token_count() (+4 more)

### Community 92 - "ErrorMessage"
Cohesion: 0.07
Nodes (33): Команды для повтора, Опциональная вкладка «Локальный ИИ» в GUI (21.12.2026), Проверки, Протокол worker и поток стадий, 23.12.2026 — Все вопросы раунда сразу, до 5 вопросов на карточку, AnswerItem, ClarificationMessage, ErrorMessage (+25 more)

### Community 93 - "RuntimeError"
Cohesion: 0.17
Nodes (19): add(), _all_name_variants(), _as_list(), choose_canonical(), key(), content_hash(), _core_payload(), DedupReport (+11 more)

### Community 94 - "standards.py"
Cohesion: 0.15
Nodes (10): _examples(), _labels(), load_standards_structure(), _parent_for(), select_standards(), _situation_rank(), situations_from_problem(), StandardNode (+2 more)

### Community 95 - "knowledge_search.py"
Cohesion: 0.16
Nodes (14): _build_index(), _card_field_signature(), _card_field_tokens(), _catalog_fingerprint(), _CatalogIndex, clear_search_caches(), fts5_available(), _fts5_ids() (+6 more)

### Community 97 - "HardwareReport"
Cohesion: 0.10
Nodes (12): choose_default_mode(), cloud_provider_configured(), ModeDecision, hardware_lines(), HardwareReport, HardwareStatus, _cached_hardware_report(), clear_hardware_cache() (+4 more)

### Community 98 - "extract_json_object"
Cohesion: 0.29
Nodes (4): 23.12.2026 — Устойчивый разбор JSON-ответа облачной модели, extract_json_object(), _stage_object(), _strip_trailing_commas()

### Community 99 - "create_database_engine"
Cohesion: 0.09
Nodes (57): create_database_engine(), migrate(), seed_domains(), load_expert_knowledge(), _refresh_metric(), seed_expert_knowledge(), SolutionTemplate, create_rule() (+49 more)

### Community 100 - "classes"
Cohesion: 0.10
Nodes (19): metadata_public, metadata_unconfirmed, noncommercial, not_collected, personal_only, redistributable_cc0, redistributable_cc_by_4, unconfirmed (+11 more)

### Community 101 - "argparse"
Cohesion: 0.20
Nodes (8): ADR-035. Сбор данных из ранее отклонённых источников: офлайн-архив, справочные записи и обогащение (24.12.2026), license_policy_summary(), load_manifest(), source_summary(), SourceArchiveError, sources_directory(), verify_manifest(), main()

### Community 102 - "TRIZ DSS"
Cohesion: 0.25
Nodes (8): TRIZ DSS, Единый слой знаний (23–24.12.2026), ИИ-сценарий в приложении (локальный Qwen по умолчанию, «Без ИИ» явно), Локальный экспериментальный ИИ (вне приложения), Модели локального ИИ, Обновление интерфейса и выбора режима (23.12.2026), Справочник физических эффектов, Установка и запуск

### Community 103 - "triz_strategy.py"
Cohesion: 0.13
Nodes (7): test_select_transformation_instead_of_foreign_example(), matches_purpose(), matrix_cell(), matrix_pair(), permission_question(), shortlist(), stems()

### Community 104 - "domains.py"
Cohesion: 0.17
Nodes (10): _candidate_method(), classify_domains(), DomainCandidate, test_ambiguous_domains_are_not_resolved_by_sort_order(), test_domain_from_morphological_forms(), test_fuzzy_matching_uses_configurable_threshold(), test_negated_domain_terms_are_not_evidence(), test_repetition_does_not_inflate_evidence() (+2 more)

### Community 105 - "QWidget"
Cohesion: 0.27
Nodes (7): card_maturity(), catalog_statistics(), _clean_list(), Maturity, maturity_summary(), missing_for_maturity(), _record()

### Community 106 - "test_task_model_and_standards.py"
Cohesion: 0.17
Nodes (7): classification_labels(), summarize_task_model(), _model(), test_pipe_example_formalized_without_hallucinating_contradiction(), test_router_selects_minimal_tool_for_each_situation(), ids(), test_task_model_distinguishes_known_facts_and_explicit_contradictions()

### Community 107 - "run_critique_stage"
Cohesion: 0.14
Nodes (19): 22.12.2026 — Пакетные application/critique по 2 решения, одиночные повторы и частичный успех, 23.12.2026 — Дробление critique-пакета при обрезке по лимиту 5000, _chunk_ids(), _enrich_items(), _filter_applications(), _filter_selection(), normalize_critique_payload(), parse_critiques_partial() (+11 more)

### Community 108 - "run_selection_stage"
Cohesion: 0.09
Nodes (16): 22.12.2026 — Selection: компактный JSON, recovery-повтор и ограниченный запрос одной идеи, 22.12.2026 — Selection: структурная валидация отделена от эвристики вопросов, 22.12.2026 — Ответы Да/Нет на уточнения, закрытые вопросы и пересчёт с учётом ответов, 22.12.2026 — Повторный выбор после уточнений и пример задачи про трубу, build_idea_recovery_prompt(), build_idea_selection(), is_empty_selection_failure(), merge_repeated_retrieval_pool() (+8 more)

### Community 109 - "Проверка рекомендаций TRIZ DSS · 19 декабря 2026"
Cohesion: 0.50
Nodes (4): Итог после исправлений, Проверка рекомендаций TRIZ DSS · 19 декабря 2026, Что проверено до исправлений, Шесть примеров исправленных показателей

### Community 110 - "test_local_ai_worker_search.py"
Cohesion: 0.31
Nodes (4): _rag_python(), _require_real_search_env(), test_prepare_search_dependencies_reuses_embedder_for_hybrid_and_semantic(), test_prepare_search_dependencies_skips_lexical()

### Community 111 - "_network_error_message"
Cohesion: 0.33
Nodes (4): ADR-033. Ограниченный повтор сетевых сбоев облачного API (23.12.2026), 23.12.2026 — Сеть/TLS на стадии application в OpenCode Go, _is_transient_network_error(), _network_error_message()

### Community 112 - "verify_matrix_supplement.py"
Cohesion: 0.31
Nodes (7): main(), read_academy(), read_foundation(), read_kaplan(), read_numbers(), read_tpu(), verify_review()

### Community 113 - "math"
Cohesion: 0.15
Nodes (5): evaluate_task(), evaluate_tasks(), _ndcg_at_k(), test_general_task_model_routes_new_domain_and_contradiction_tasks(), test_independent_eval_metrics_are_reproducible_and_honest()

### Community 115 - "fixture"
Cohesion: 0.17
Nodes (12): Аудит и модернизация базы знаний TRIZ DSS (23.12.2026), Внешние источники (проверка 23.12.2026; решения пересмотрены 24.12.2026), Дополнение 24.12.2026 — данные из ранее отклонённых источников (ADR-035), Дополнение 24.12.2026 — модернизация знаний и поиска (ADR-036), Дубликаты и пересечения, Качество и ограничения, Методика, Ограничения (+4 more)

### Community 116 - "apply_overrides"
Cohesion: 0.32
Nodes (3): apply_overrides(), test_unknown_override_rejected(), test_user_overrides_are_isolated_and_take_priority()

### Community 117 - "WorkerSession"
Cohesion: 0.07
Nodes (21): ADR-029. Все вопросы раунда показываются сразу; до 5 вопросов на карточку (23.12.2026), 22.12.2026 — Исправлено зависание retrieval в worker при ленивом импорте e5, 22.12.2026 — Один видимый уникальный вопрос за раунд, консервативные перефразы и защита GUI от поздних раундов, AnalysisPayload, AnswerGroup, task_digest(), TaskContextEdits, cards_by_id() (+13 more)

### Community 118 - "Пилот Qwen3-8B на RTX 4060 (CUDA) — 21.12.2026"
Cohesion: 0.40
Nodes (5): Запуск и параметры, Источники и проверка, Локальные выдержки-кандидаты (`tools/triz_context.py`), Пилот Qwen3-8B на RTX 4060 (CUDA) — 21.12.2026, Фактические результаты пилота 8B

### Community 120 - "json"
Cohesion: 0.06
Nodes (35): DictionaryButton, DictionaryJob, DomainDialog, create_domain(), delete_domain(), list_domains(), load_domain_terms(), parse_keywords() (+27 more)

### Community 121 - "._process"
Cohesion: 0.13
Nodes (3): boolean_box(), missing_questions(), Question

### Community 122 - "Engine"
Cohesion: 0.22
Nodes (9): RAG-пилот: аудит базы, дополнение, гибридный поиск и многоэтапный анализ (21.12.2026), Аудит базы, Команды, Модель, эмбеддинги и кэш, Ограничения RAG-пилота, Проверки, Сравнение retrieval: lexical vs hybrid, Файлы и границы (+1 more)

### Community 123 - "QDialog"
Cohesion: 0.22
Nodes (9): Датасет (`tools/triz_dataset.py`), Запуск и повтор, Итог и границы, Модель, Окружение, зависимости и GPU, Первый неудачный прогон и исправление памяти, Пробное QLoRA-обучение Qwen3-8B на RTX 4060 — 21.12.2026, Проверки и ограничения QLoRA (+1 more)

### Community 126 - "ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026)"
Cohesion: 0.25
Nodes (4): ADR-032. Дизайн-система, аппаратный выбор режима и компактные промпты (23.12.2026), AccelerationBackend, register_acceleration_backend(), build_stylesheet()

### Community 128 - "Exception"
Cohesion: 0.29
Nodes (6): 23.12.2026 — замер промптов после оптимизации, 24.12.2026 — замеры после сбора ранее отклонённых источников, 24.12.2026 — итоговые замеры после модернизации, Время анализа серверной задачи, Контекст и промпты, estimate_tokens_conservative()

### Community 129 - "analyze"
Cohesion: 0.13
Nodes (16): analyze(), _sentence_with(), split_sentences(), test_causal_construction_patterns_are_technical(), test_general_construction_patterns_are_potential(), test_general_contradiction_does_not_force_engineering_matrix(), test_multiple_physical_conflicts_in_separate_sentences(), test_negated_causal_construction_is_not_a_contradiction() (+8 more)

### Community 130 - "Рассмотрение потенциальных дубликатов знаний (24.12.2026)"
Cohesion: 0.33
Nodes (6): Все рассмотренные пары, Итог, Приложение: исходная выборка 226 пар и 2 пары после первого структурирования, Рассмотрение потенциальных дубликатов знаний (24.12.2026), Текущие 36 пар, Текущий результат дедупликации (после чистки метаданных функций)

### Community 133 - "engineering_functions.py"
Cohesion: 0.15
Nodes (15): _action_map(), _alias_index(), classify_text(), function_keys(), function_label(), function_labels(), function_search_text(), keys_for_actions() (+7 more)

### Community 134 - "StageMeta"
Cohesion: 0.17
Nodes (15): Дополнение (22.12.2026): пакетные application/critique и частичный успех, FeasibilityContext, build_application_prompt(), build_application_retry_prompt(), build_critique_prompt(), build_critique_retry_prompt(), build_local_critique_prompt(), _compact_analysis_brief() (+7 more)

### Community 139 - "json"
Cohesion: 0.12
Nodes (16): audit_eval_set(), audit_knowledge(), EvalSetError, load_independent_eval_tasks(), render_audit_markdown(), _load_dataset_module(), _package(), test_collected_sources_manifest_and_reference_packs_are_honest() (+8 more)

### Community 140 - "._provider"
Cohesion: 0.11
Nodes (4): _detail_card(), _is_non_catalog_method(), _plain_label(), _stat_card()

### Community 141 - "knowledge_pack.py"
Cohesion: 0.25
Nodes (12): bundled_pack_directory(), _clean(), entry_content_hash(), load_bundled_packages(), load_package(), LoadedPackage, PackageError, _string_list() (+4 more)

### Community 143 - "test_triz_reselection_pipeline.py"
Cohesion: 0.20
Nodes (12): _analysis(), cards(), test_fallback_prompts_require_recheck_with_answers(), test_is_empty_selection_failure_is_strict(), test_merge_repeated_retrieval_pool_includes_prior_cards_with_metadata(), test_pipeline_open_question_gets_corrective_retry(), fake_runner(), test_pipeline_primary_empty_selection_is_clear_error() (+4 more)

### Community 145 - "test_triz_selection_filter.py"
Cohesion: 0.25
Nodes (11): _all_bad_selection(), _analysis(), cards_by_id(), _issued(), _mixed_selection(), test_all_bad_questions_primary_retries_once_then_accepts_empty_questions(), test_mixed_selection_keeps_all_methods_and_filters_only_bad_questions(), runner() (+3 more)

### Community 146 - "test_hardware.py"
Cohesion: 0.33
Nodes (12): _project(), _result(), _runner(), run(), test_acceleration_backend_registry_is_extensible(), test_cuda_available_with_compatible_gpu_driver_vram_and_model(), test_gpu_without_cuda_build_is_not_considered_ready(), test_insufficient_vram_status() (+4 more)

### Community 147 - "_run_worker"
Cohesion: 0.23
Nodes (9): _app_item(), _contexts_from_prompt(), _prompt_ids(), _run_worker(), test_worker_audit_rejects_initial_then_targeted_alternative_passes_same_pipeline(), test_worker_audit_targeted_search_cancellation_and_error(), test_worker_audit_targeted_search_empty_keeps_partial_honest(), test_worker_audit_targeted_search_respects_max_methods() (+1 more)

## Knowledge Gaps
- **2 isolated node(s):** `PYTHONPATH`, `triz-dss`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1152 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `MainWindow` connect `.__init__` to `analyze`, `main.py`, `test_xlsx_dictionary.py`, `triz_dss/__init__.py`, `QDialog`, `LLMProvider`, `.evaluate_solution`, `workbook_lexicon.py`, `RuntimeStatus`, `pytest`, `ui/local_ai.py`, `LocalAITab`, `make_result`, `xlsx_dictionary.py`, `solve`, `MainWindow`, `22.12.2026 — Несколько разных вариантов решения, дедупликация и явная проверка запретов`, `Event`, `FakeBackend`, `._ai_ui_active`, `Path`, `HardwareReport`, `create_database_engine`, `WorkerSession`, `.analyze_task`, `json`, `._process`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 87 inferred relationships involving `MainWindow` (e.g. with `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)` and `LLMProvider`) actually correct?**
  _`MainWindow` has 87 INFERRED edges - model-reasoned connections that need verification._
- **What connects `PYTHONPATH`, `triz-dss` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `._execute` be split into smaller, more focused modules?**
  _Cohesion score 0.12096774193548387 - nodes in this community are weakly interconnected._
- **Why does `Журнал работ` connect `Журнал работ` to `._execute`, `LLMProvider`, `test_local_ai_worker_search.py`, `RuntimeStatus`, `DEVELOPMENT_PLAN.md`, `infrastructure/local_ai.py`, `ui/local_ai.py`, `12 декабря 2026 — оценка решений по § 14–16`, `Шаблон следующей записи`, `analyze`, `feasibility.py`, `LocalAIWorkerProcess`, `triz_pipeline.py`, `._ai_ui_active`, `Path`, `LlamaCliRunner`, `ErrorMessage`, `extract_json_object`, `run_critique_stage`, `run_selection_stage`, `_network_error_message`, `WorkerSession`, `.analyze_task`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Are the 43 inferred relationships involving `LocalAITab` (e.g. with `Границы продукта` and `ADR-025. Единый ИИ-сценарий по умолчанию, карточка задачи, динамические раунды, идеи модели и предварительные оценки (22.12.2026)`) actually correct?**
  _`LocalAITab` has 43 INFERRED edges - model-reasoned connections that need verification._
- **Should `Журнал работ` be split into smaller, more focused modules?**
  _Cohesion score 0.022222222222222223 - nodes in this community are weakly interconnected._