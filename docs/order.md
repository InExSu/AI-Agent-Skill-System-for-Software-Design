# Пример ревью заказа

Вход — [заказ](../skills/drakonhub/examples/hierarchy/README.md) с двумя
попытками оплаты. Нужно убедиться, что без товара платёж не начинается,
а после двух неудач резерв снимается ровно один раз.

```sh
python3 design.py plan review --model hierarchy --effects
python3 examples/order_review.py > order-review.json
python3 design.py check order-review.json
```

Второй вызов проверяет соответствие JS источнику и запускает настоящее CLI
примера через Node. Эффекты имитируются журналом. Отчёт привязан к содержимому
`machines.mjs`. При несовпадении с ожиданием скрипт завершается с ошибкой.

| Товар | Ответы оплаты | Ожидаемый журнал |
|---|---|---|
| Нет | Успех | `accepted reject` |
| Есть | Отказ, успех | `accepted reserve attempt attempt paid ship` |
| Есть | Два отказа | `accepted reserve attempt attempt release reject` |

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
