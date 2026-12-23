# Время анализа серверной задачи

19.12.2026 на 963267a в Windows 10.0.26300, Intel64 Family 6 Model 165, Python 3.12.16 первый расчёт занял 0,4359 с. Для следующих десяти медиана составила 0,34545 с, диапазон от 0,3029 до 0,3758 с. Все 11 запусков уложились в 3 с.

После переноса вычислений в фон 19.12.2026 в той же среде первый расчёт занял 0,4769 с, медиана следующих десяти 0,3905 с, диапазон от 0,3301 до 0,4233 с. В сценарий ниже добавлено ожидание завершения фоновых шагов.

Каждый раз открываем новое окно в одном процессе. Отсчёт начинается перед вставкой текста и заканчивается после обработки событий Qt с результатами. Выбираем первый вариант ответа после пустого для первого вопроса, остальные пропускаем. Подготовка стандартной временной базы, создание окна и ожидание пользователя в замер не входят. Результат относится к одному сценарию в режиме offscreen.

Для повторения запустите PowerShell 7 из корня проекта с Python 3.12 и установленными зависимостями.

```powershell
$env:PYTHONPATH="$PWD\.deps;$PWD\src"
$env:QT_QPA_PLATFORM='offscreen'
@"
from PySide6.QtWidgets import QApplication
from triz_dss.main import MainWindow
from time import perf_counter
import statistics
app=QApplication([])
from triz_dss.infrastructure.database import create_database_engine
from triz_dss.main import initialize_knowledge
from time import sleep
import tempfile,pathlib
tmp=tempfile.TemporaryDirectory()
engine=create_database_engine(pathlib.Path(tmp.name)/'kb.sqlite')
initialize_knowledge(engine)
def wait_for_result(w):
 deadline=perf_counter()+10
 while w.background.busy:
  app.processEvents()
  sleep(0.001)
  assert perf_counter()<deadline
times=[]
for i in range(11):
 w=MainWindow(engine)
 w.show()
 app.processEvents()
 t=perf_counter()
 w.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
 w.run_analysis()
 wait_for_result(w)
 for j,box in enumerate(w.answers.values()):
  if j==0: box.setCurrentIndex(1)
  w.next_button.click()
  wait_for_result(w)
 app.processEvents()
 times.append(round(perf_counter()-t,4))
 assert w.current_question is None and 'Кеширование' in w.output.toPlainText(),w.output.toPlainText()[:200]
 w.close()
 w.deleteLater()
print(times,statistics.median(times[1:]))
engine.dispose()
tmp.cleanup()
"@ | python -
```

## 23.12.2026 — замер промптов после оптимизации

Методика: одинаковый скрипт на исходном коммите `160779e` и после изменений вызывал сборщики промптов `tools/triz_pipeline.py` для одной инженерной задачи («определить направление течения воды в трубе без вскрытия», стальная труба, доступ снаружи) и 4 реальных карточек каталога (`acoustic-levitation`, `acoustic-streaming`, `air-classification`, `archimedes-screw`). Токены оценены консервативно `triz_context_budget.estimate_tokens_conservative` (без токенизатора Qwen; это оценка, а не фактический подсчёт моделью). Живой запуск Qwen/облака в Linux-окружении недоступен: нет `llama-cli`, GGUF-модели и ключей API.

| Промпт | До, токенов (оценка) | После, токенов (оценка) | Изменение |
| --- | ---: | ---: | ---: |
| `analysis` | 1428 | 1142 | −20,0% |
| `selection` | 3853 | 3450 | −10,5% |
| `selection` (повторный) | 4341 | 3927 | −9,5% |
| `selection_recovery` | 764 | 764 | 0% |
| `application` | 3631 | 3041 | −16,2% |
| `application_retry` | 2556 | 2281 | −10,8% |
| `local_critique` | 2679 | 2585 | −3,5% |
| `critique` | 2917 | 2648 | −9,2% |
| Основные 4 стадии (`analysis`+`selection`+`application`+`critique`) | 11829 | 10281 | −13,1% |

Сокращение достигнуто устранением повторов правил и передачей компактного разбора (`_compact_analysis_brief`) вместо полного JSON на стадиях выбора/применения/критики; проверяемые правила достоверности, схемы JSON, ID каталога и валидаторы сохранены. В промпты добавлены ограничения объёма ответа (краткие списки, 1–2 предложения, rationale до 12 слов), однако `STAGE_MAX_TOKENS` (700/800/1800/2600) и облачные минимумы не изменены ради совместимости с существующими контрактами и тестами.

Фактические выходные токены и время ответа LLM до/после **не измерены** (нет локальной модели/ключа облака в среде); целевой ориентир сокращения вывода на 30–60% не подтверждён живым замером и не заявляется достигнутым. Косвенно компактность обеспечена инструкциями и тестами на структуру ответов. Полный набор тестов: `585 passed, 2 skipped, 14 subtests passed` за 82,96 с; это время тестов, а не анализа задачи.
