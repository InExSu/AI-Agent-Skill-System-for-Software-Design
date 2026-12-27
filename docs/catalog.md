# Каталог навыков

Начните с [выбора задачи](../skills/software-design/SKILL.md). Зависимости нужны для установки. Система открывает инструкции по мере работы.

Основных и профильных навыков — 26. Расширений — 3. Прежних имён — 5.

## Вход

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [software-design](../skills/software-design/SKILL.md) | Выбрать процесс проектирования, исправления или ревью программы. Согласовать требования, ДРАКОН, код и доказательства. Use for software design, change planning and verification across skills. Пропускай для простого ответа без изменения проекта. | — |

## Требования и архитектура

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [spec-first-engineering](../skills/spec-first-engineering/SKILL.md) | Проектировать и проверять поведение по требованиям, инвариантам и независимым примерам. Для сложных схем, внешних записей и повторяющихся ошибок. Spec-first engineering, spec-driven development. | — |
| [state-machine-if-improves-understanding](../skills/state-machine-if-improves-understanding/SKILL.md) | Решить, когда нелинейные переходы, ожидание и повторы оправдывают конечный автомат Шалыто. State machine or simple function. | — |
| [noosphere](../skills/noosphere/SKILL.md) | Назначить владельцев общего состояния ns и отделить его от локальных данных автоматов и чистых вычислений. Shared application state. | — |
| [pure-functions](../skills/pure-functions/SKILL.md) | Отделить чистые вычисления JS/TS от состояния и эффектов. Применяй для расчётов и преобразований с явными аргументами. Pure functions. | — |
| [self-test-design](../skills/self-test-design/SKILL.md) | Спроектировать встроенные проверки, наблюдаемые состояния и TestPort. Проверить запрет нежелательного эффекта. Design for test, BIST. | — |

## Схемы и генерация

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [drakon-silhouette](../skills/drakon-silhouette/SKILL.md) | Fast DRAKON silhouette from code: extract the finite control automaton (Shalyto automata programming) — control states and transitions — and drop the infinite set of computational states. Draw only the skeleton, not every line of code. Use when the user asks for a quick silhouette, «силуэт», «состояния управления», «машина состояний по коду», «не впихивай весь код в схему», or wants to see the control flow of a function, worker or protocol. Do NOT use for full detailed diagrams, mind maps, BPMN/UML, or when the real DrakonHub engine must be verified — that is the slower `drakonhub` skill. | — |
| [drakonhub](../skills/drakonhub/SKILL.md) | ДРАКОН по тексту, проверка .drakon, маршрутов, модели и трасс исполнения. Build, render and check DrakonHub diagrams and finite models. Для генерации программы переходи к drakon-4-code. | — |
| [drakon-4-code](../skills/drakon-4-code/SKILL.md) | Управление из исполняемых ДРАКОН-схем, генерация JS или PHP, анализ переходов и проверка дрейфа. Compile DRAKON, audit hierarchy and test generated programs. Не применять к рисунку без исполняемого контракта. | drakonhub |

## Реализация и стиль

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [if-condition-refactor](../skills/if-condition-refactor/SKILL.md) | Извлечь повторяющиеся или сложные условия в предикаты с сохранением порядка вычисления. Refactor if and switch. | — |
| [explicit-boolean-returns](../skills/explicit-boolean-returns/SKILL.md) | Устранить неоднозначность логического результата, кода выхода и предметного статуса. Use for predicates, shell exit codes and return conventions. | — |
| [rwd-chain](../skills/rwd-chain/SKILL.md) | Построить цепочку RWD или разделить монолитную процедуру на шаги с общим отказом. Профили PHP и JS. | — |
| [hungarian-notation](../skills/hungarian-notation/SKILL.md) | Типовые префиксы только по просьбе или соглашению проекта. Сохраняй внешние ключи и протоколы. Hungarian notation. | — |
| [constant-naming-convention](../skills/constant-naming-convention/SKILL.md) | Именовать константы со значением в имени только при явном соглашении проекта. Не переименовывай внешний API. Constant naming. | — |

## Проверка

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [tdd-bugfix](../skills/tdd-bugfix/SKILL.md) | Исправить воспроизводимый дефект через тест на исходной версии, минимальную правку и рефакторинг. Use for a regression, failing behavior or bug fix. Для новой функции начни с требований. | — |
| [quality-tests](../skills/quality-tests/SKILL.md) | Спроектировать независимые проверки наблюдаемого поведения и выявить тесты, повторяющие реализацию. Behavioral testing. | — |
| [proof-of-correctness](../skills/proof-of-correctness/SKILL.md) | Проверить локальное рассуждение о корректности по контракту, инварианту и границе доверия. Для полного перебора нужна модель. Correctness review. | — |
| [pluscal-tlc-model-checking](../skills/pluscal-tlc-model-checking/SKILL.md) | Проверить в PlusCal/TLC инварианты и живость ограниченной модели с конкуренцией, блокировками, повторами и dry-run. Model checking. | — |
| [drift-check](../skills/drift-check/SKILL.md) | Найти обещанные, но отсутствующие результаты и изменения за пределами задачи. Сверить спецификацию, код и документацию. Scope drift. | — |

## Интерфейс и игры

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [game-ui-probe](../skills/game-ui-probe/SKILL.md) | Проверить в браузере видимость, геометрию, камеру и ввод по наблюдаемым кадрам. Game and web UI testing. | — |
| [casual-game-graphics](../skills/casual-game-graphics/SKILL.md) | Улучшить отклик, читаемость и визуальные эффекты казуальной браузерной игры. Casual game graphics. | — |

## Независимое ревью

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [elephant-goldfish-review](../skills/elephant-goldfish-review/SKILL.md) | Организовать независимое ревью плана без контекста автора, если разрешена работа с отдельным рецензентом. Fresh-context review. | — |
| [gauntlet-loop](../skills/gauntlet-loop/SKILL.md) | Сравнивать результат с реальным эталоном при явном запросе на независимого критика и согласованном бюджете. Gauntlet loop. | — |

## Работа агента

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [ru-psychoagent](../skills/ru-psychoagent/SKILL.md) | Проектировать контур восприятия, планирования, действия и обратной связи агента. Agent architecture. | — |
| [agent-token-budget](../skills/agent-token-budget/SKILL.md) | Контролировать объём контекста, вывод инструментов и стоимость сессии. Для сокращения текста используй token-economy. Context budget. | — |
| [token-economy](../skills/token-economy/SKILL.md) | Сократить текст или промпт по запросу об экономии токенов. Сохраняй критерии приёмки, читаемость кода и точные сообщения об ошибках. Token economy. | — |

## Окружение

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [orca-ade](../extensions/orca-ade/SKILL.md) | Работа в Orca ADE через CLI при явном выборе этой среды. Терминалы, worktree и согласованные задачи исполнителей. Orca workspace. | — |
| [browser-background](../extensions/browser-background/SKILL.md) | Работа в фоновом окне только при использовании Orca computer. Не активируй для других браузерных инструментов. | orca-ade |
| [mail-vpn-smtp](../extensions/mail-vpn-smtp/SKILL.md) | Разобрать сбой собственного почтового клиента при работающем VPN по настройкам и сообщениям клиента. Только для явно запрошенной поддержки почты. Thunderbird SMTP. | — |

## Совместимость

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [spec-driven-dev](../skills/spec-driven-dev/SKILL.md) | Прежнее имя для шаблона спецификации и проверки связей требований с критериями приёмки. | spec-first-engineering |
| [altitude-prompt](../skills/altitude-prompt/SKILL.md) | Прежнее имя для раздела «Цель задачи» в software-design. | software-design |
| [depth-prompt](../skills/depth-prompt/SKILL.md) | Прежнее имя для раздела «Глубина проверки» в software-design. | software-design |
| [range-prompt](../skills/range-prompt/SKILL.md) | Прежнее имя для раздела «Охват задачи» в software-design. | software-design |
| [spaghetti-rwd](../skills/spaghetti-rwd/SKILL.md) | Прежнее имя для разбора монолитной процедуры по правилам rwd-chain. | rwd-chain |
