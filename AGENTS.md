# Инструкции для работы над TRIZ DSS

В начале каждой задачи и после восстановления контекста сначала прочитайте этот файл целиком. Проверьте корень репозитория через `git rev-parse --show-toplevel`, ветку и локальные правки через `git status -sb`. Основная рабочая копия на этом компьютере — `F:\triz`. Архив в `.research` не является рабочей копией.

Каждое содержательное изменение фиксируйте в `docs/PROGRESS.md` с датой, затронутыми файлами, результатами проверок и ограничениями. Сверяйте статус с `DEVELOPMENT_PLAN.md` и оформляйте проверенные изменения отдельными коммитами. Перед отправкой проверяйте состав коммита, не включайте посторонние правки, локальные базы и кэши.

Перед изменениями изучите [полное ТЗ](docs/SPECIFICATION.md), соответствующие разделы [плана](DEVELOPMENT_PLAN.md), [архитектурные решения](docs/ARCHITECTURE_DECISIONS.md) и [журнал](docs/PROGRESS.md). Соблюдайте пользовательские инструкции и не теряйте существующие изменения.

## Границы продукта

- Автономное десктопное приложение Windows/Linux с русским интерфейсом. Во время эксплуатации интернет и сетевые обращения не требуются. Не создавать веб-приложение, HTTP-сервер или микросервисы.
- Запрещены LLM, нейросети, модели машинного обучения, Ollama и внешние AI/API для анализа текста. Используйте детерминированные словари, морфологию, правила и шаблоны.
- Стек по ТЗ: Python 3.12, PySide6, SQLite, SQLAlchemy 2.0, Alembic, pymorphy3, RapidFuzz, Pydantic, pytest, pytest-qt, Ruff, mypy и PyInstaller.
- Модульный монолит: представление, приложение, предметное ядро и инфраструктура. Ядро не зависит от GUI и конкретной БД. Изменения структуры допустимы с обоснованием.
- Поддерживайте объяснимость, воспроизводимость и все 40 приёмов; не подменяйте алгоритмы заготовленными ответами или случайными оценками. Не ограничивайте выдачу фиксированным числом решений.
- Матрица 39 × 39 должна происходить из проверенного источника; отличайте пустую ячейку от отсутствующих данных. Не выдумывайте значения. При отсутствии источника фиксируйте блокировку и не объявляйте модуль готовым.
- Правила интерпретируются безопасно, без eval/exec и произвольного кода; неизвестные факты не равнозначны истинным или ложным. Текст задач не записывается в постоянные логи; пользовательская БД находится в системном каталоге данных приложения.
- Не добавляйте историю задач, авторизацию или экспорт отчётов без отдельного запроса. Подробные требования и исключения смотрите в ТЗ.

## Процесс и учёт

1. Перед работой проверьте фактическое состояние файлов и применимые требования ТЗ. Выбирайте следующий этап по зависимостям.
2. Реализуйте и проверяйте работу по этапам, включая необходимые тесты; исправляйте обнаруженные ошибки. После крупного модуля проводите ревью.
3. Обновляйте DEVELOPMENT_PLAN.md и docs/PROGRESS.md в рамках соответствующей работы: указывайте результат, команды и фактические итоги проверок, незавершённое и блокировки. Отмечайте готовность только при наличии доказательств.
4. Фиксируйте существенные архитектурные решения и их последствия в docs/ARCHITECTURE_DECISIONS.md. При изменении требований сохраняйте связь с исходным ТЗ и уточняйте противоречия.
5. Не заявляйте о запуске тестов, сборок или экспериментальных результатов без фактической проверки. Описывайте ограничения и незапущенные проверки явно.
6. Перед заявлением о завершении проекта выполните проверки из разделов 23, 27 и 28 ТЗ и docs/ACCEPTANCE.md, включая сборки и проверку на обеих ОС, или явно укажите, что осталось непроверенным.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

### Локальный запуск Graphify в Windows

- Выполняйте команды из корня проекта через `& .\.graphify-venv\Scripts\python.exe -m graphify`, например `& .\.graphify-venv\Scripts\python.exe -m graphify def solve` или `& .\.graphify-venv\Scripts\python.exe -m graphify query "solve" --budget 500`.
- После изменения кода обновляйте граф командой `& .\.graphify-venv\Scripts\python.exe -m graphify update .`, затем обновляйте статическую схему командой `& .\.graphify-venv\Scripts\python.exe -m graphify export svg`. Если локальное окружение отсутствует, восстановите его по `docs/GRAPHIFY.md`.
- Текущий граф построен только по исходному коду и тестам через локальный AST-анализ. Документация не проходила семантическое извлечение; граф является ориентиром, а требования и фактическую реализацию проверяйте по исходным файлам.
