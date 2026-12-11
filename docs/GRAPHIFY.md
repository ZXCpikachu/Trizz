# Граф проекта Graphify

Graphify — отдельный инструмент разработчика, а не зависимость и не часть работающего приложения TRIZ DSS. Текущий граф создан локальным AST-анализом кода и тестов, без сетевых AI-сервисов. Документация и ТЗ не проходили семантическое извлечение; отсутствующая в графе связь не означает, что её нет в проекте. Выведенные и предположительные связи следует сверять с кодом.

- `graphify-out/graph.html` — интерактивный граф; для загрузки библиотеки vis-network с unpkg.com требуется интернет.
- `graphify-out/graph.svg` — статическая схема, доступная без сетевой загрузки библиотек.
- `graphify-out/graph.json` — данные графа для запросов.
- `graphify-out/GRAPH_REPORT.md` — отчёт о структуре и сообществах.
- `.codex/skills/graphify/SKILL.md` и `AGENTS.md` — инструкции по использованию графа в Codex.

На Windows команды выполняются из корня проекта в PowerShell:

```powershell
& .\.graphify-venv\Scripts\python.exe -m graphify def solve
& .\.graphify-venv\Scripts\python.exe -m graphify query "solve" --budget 500
& .\.graphify-venv\Scripts\python.exe -m graphify update .
```

После изменения кода запускайте `update`, затем `graphify export svg` для обновления статической схемы; это локальный анализ без LLM. В управляемой среде запрос или обновление может требовать разрешения на запись служебных файлов в проект. Локальный кэш и журнал запросов не версионируются; основные результаты графа включены в Git.

Для восстановления окружения в обычной Windows-среде с Python 3.12 и доступом к PyPI:

```powershell
py -3.12 -m venv .graphify-venv
& .\.graphify-venv\Scripts\python.exe -m pip install graphifyy==0.9.129 matplotlib==3.11.2 scipy==1.18.1
```

Для полного повторного построения именно структурного графа:

```powershell
& .\.graphify-venv\Scripts\python.exe -m graphify extract . --code-only --max-workers 1
& .\.graphify-venv\Scripts\python.exe -m graphify cluster-only . --no-label
& .\.graphify-venv\Scripts\python.exe -m graphify export svg
```

Для экспорта SVG крупного графа NetworkX использует SciPy. Установка Graphify и SciPy из интернета нужна только разработчику. Само приложение по-прежнему предназначено для автономной работы. Источник инструмента: [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify).
