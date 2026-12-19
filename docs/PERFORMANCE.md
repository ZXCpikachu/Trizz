# Время анализа серверной задачи

19.12.2026 на 963267a в Windows 10.0.26300, Intel64 Family 6 Model 165, Python 3.12.16 первый расчёт занял 0,4359 с. Для следующих десяти медиана составила 0,34545 с, диапазон от 0,3029 до 0,3758 с. Все 11 запусков уложились в 3 с.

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
from triz_dss.infrastructure.database import create_database_engine,migrate
from triz_dss.infrastructure.domain_repository import seed_domains
from triz_dss.infrastructure.expert_knowledge import seed_expert_knowledge
from triz_dss.infrastructure.matrix_review import seed_classical_matrix
from triz_dss.infrastructure.principle_reference import seed_principle_references
from triz_dss.infrastructure.seed import seed_parameters,seed_principles
from sqlalchemy.orm import Session
import tempfile,pathlib
tmp=tempfile.TemporaryDirectory()
engine=create_database_engine(pathlib.Path(tmp.name)/'kb.sqlite')
migrate(engine)
with Session(engine) as s:
 for seed in (seed_principles,seed_principle_references,seed_parameters,seed_domains,seed_classical_matrix,seed_expert_knowledge): seed(s)
 s.commit()
times=[]
for i in range(11):
 w=MainWindow(engine)
 w.show()
 app.processEvents()
 t=perf_counter()
 w.input.setPlainText("Необходимо увеличить производительность сервера без увеличения энергопотребления")
 w.run_analysis()
 for j,box in enumerate(w.answers.values()):
  if j==0: box.setCurrentIndex(1)
  w.next_button.click()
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
