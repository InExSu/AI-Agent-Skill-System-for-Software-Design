# Пример ревью заказа

Вход — [заказ](../skills/drakonhub/examples/hierarchy/README.md) с двумя
попытками оплаты. В примере каждый ответ означает явный успех или отказ.
Потерю ответа после реальной записи нужно моделировать отдельно.

- R1. Без товара платёж не начинается.
- R2. Если после отказа вторая попытка проходит, заказ отправляется один раз.
- R3. После двух отказов резерв снимается ровно один раз, отправка запрещена.

| № | Дано | Когда | Тогда | Покрывает |
|---|------|-------|-------|-----------|
| A1 | Нет товара | Успех в списке ответов | `accepted reject` | R1 |
| A2 | Есть товар | Отказ, успех | `accepted reserve attempt attempt paid ship` | R2 |
| A3 | Есть товар | Два отказа | `accepted reserve attempt attempt release reject` | R3 |

```sh
python3 design.py plan review --model hierarchy --effects
python3 skills/spec-first-engineering/scripts/trace_audit.py docs/order.md
python3 examples/order_review.py > order-review.json
python3 design.py check order-review.json
```

Аудит находит требования без критериев и ссылки на неизвестные ID.
[Пример](../examples/order_review.py) независимо задаёт три ожидаемых
журнала, проверяет свежесть генерации и запускает Node. Для каждого входа
он сравнивает исход и события с ожиданиями, затем полную трассу JS
с трассой интерпретатора ДРАКОН. Расхождение прерывает проверку.
Эффекты имитируются журналом. Отчёт привязан к содержимому `machines.mjs`.
Шаг `contract` называет правила, `conformance` показывает результат по каждому ID.

## Что проверять в иерархии

```sh
manifest=skills/drakonhub/examples/hierarchy/hierarchy.json
python3 skills/drakon-4-code/scripts/hierarchy_map.py "$manifest" --mermaid
python3 skills/drakon-4-code/scripts/hierarchy_audit.py "$manifest"
node --test skills/drakon-4-code/examples/project-js/test.mjs
```

```mermaid
flowchart TD
  order[Заказ] --> fulfillment[Подготовка]
  fulfillment --> stock[Резерв]
  fulfillment --> payment[Оплата]
```

Карта показывает вызовы. Последовательность и условия задаёт
[схема подготовки](../skills/drakonhub/examples/hierarchy/fulfillment.dsl).
Аудит проверяет 57 элементов покрытия на 10 входах и отмечает транзитный
режим `payment.NEW`. Его удаление изменит трассу и расход шагов.
Изучите эти последствия до рефакторинга.

Отдельный тест профиля проверяет типы и границы доступа к полям `ns`.
Он не является частью примера заказа. Для одновременных оплаты и резерва
требуется [другая модель](../skills/drakonhub/examples/concurrent-order/README.md).
В ней отказ резерва может потребовать возврата уже списанных денег.
