# Расход по моделям

Если среда уже ведёт журнал с этими полями, возьми локальную выборку одного
сценария до изменения и после него. Одна строка JSON соответствует одному
запросу. Сравнивай одинаковые единицы списания. Пример выводит только суммы
и число запросов с известным значением каждого поля.

```sh
python3 - usage/usage.jsonl <<'PYTHON'
from collections import defaultdict
from decimal import Decimal
import json, sys
groups = defaultdict(list)
with open(sys.argv[1], encoding="utf-8") as log:
    for line in log:
        if line.strip():
            row = json.loads(line, parse_float=Decimal)
            groups[row["model"]].append(row)
for model, rows in groups.items():
    print(model, "requests", len(rows))
    for field in ("prompt_tokens", "cached_tokens", "completion_tokens", "credit"):
        values = [row[field] for row in rows if row.get(field) is not None]
        if values:
            print(field, sum(values), "reported", len(values))
PYTHON
```

Пропуск поля означает отсутствие измерения. Проверь, включён ли кэш
во входные токены. Не складывай пересекающиеся счётчики. Если длина истории
упала, повтори проверку качества на тех же задачах.
