---
name: drakonhub
license: MIT
description: "ДРАКОН по тексту, проверка .drakon, маршрутов, модели и трасс исполнения. Build, render and check DrakonHub diagrams and finite models. Для генерации программы переходи к drakon-4-code."
---

# От требования к проверяемой схеме

1. Отдели исходы и наблюдаемые эффекты от способов вычисления. Выпиши ожидаемые
   пути **до** создания графа. Сохрани отрицания, границы, порядок и лимиты.
2. Выбери простейшую достаточную конструкцию по таблице. Для циклов проверь
   ноль, один и несколько проходов. Для каждого вопроса проверь оба ответа.
3. Для новых нативных схем используй канонический DSL. Собери, прочитай обратно,
   сравни с исходным требованием. Не правь результат генератора вручную.
4. Сохрани контрпример при нарушении. Укажи, что осталось за пределами модели.
   Проверка формата, перебор и осмотр в Desktop — отдельные результаты.

| Когда | Открыть |
|---|---|
| Один алгоритм, файл, CLI, форматы и рендер | [Руководство](GUIDE.md) и [формат](reference/file-format.md) |
| Поведение зависит от входа | [Интерпретатор](reference/interpreter.md) |
| Родитель ждёт исход ребёнка | [Иерархия](reference/hierarchy.md) |
| Важны порядки выполнения независимых автоматов | [Владение данными и планировки](reference/control-data-contract.md) |
| Родитель вызывает группу | [Композиция](reference/composition.md) |
| Диаграмма состояний или последовательности | [Форматы .sm и .seq](reference/sequence-and-state.md) |

Минимальная проверка из папки навыка с Python 3. Записывай результат в новый файл.

```sh
out=$(mktemp -d)
python3 scripts/drakon_build.py templates/order.dsl "$out/order.drakon" --expect templates/order.paths.json
python3 scripts/drakon_tool.py read "$out/order.drakon"
python3 scripts/drakon_run.py check templates/silhouette.drakon templates/silhouette.model.json
```

Для подробного примера см. [обработку заказов](examples/warehouse/README.md).
