# Каталог навыков

Начните с [выбора задачи](../skills/software-design/SKILL.md). Зависимости нужны для установки. Система открывает инструкции по мере работы.

Основных навыков — 19. Расширений — 7. Прежних имён — 15.

## Вход

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [software-design](../skills/software-design/SKILL.md) | Выбрать процесс проектирования, исправления или ревью программы. Согласовать требования, ДРАКОН, код и доказательства. Use for software design, change planning and verification across skills. Пропускай для простого ответа без изменения проекта. | — |

## Требования и архитектура

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [spec-first-engineering](../skills/spec-first-engineering/SKILL.md) | Проектировать и проверять поведение по требованиям, инвариантам и независимым примерам. Для сложных схем, внешних записей и повторяющихся ошибок. Spec-first engineering, spec-driven development. | — |
| [state-design](../skills/state-design/SKILL.md) | Выбрать между линейной функцией и автоматом Шалыто, разделить режимы, данные и эффекты, назначить владельцев полей ns. State design, Noosphere. | — |
| [pure-functions](../skills/pure-functions/SKILL.md) | Отделить чистые вычисления JS/TS от состояния и эффектов. Применяй для расчётов и преобразований с явными аргументами. Pure functions. | — |

## Схемы и генерация

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [drakon-silhouette](../skills/drakon-silhouette/SKILL.md) | Показать состояния управления и переходы по коду в виде силуэта ДРАКОН. Для детальных схем и проверки движка открой drakonhub. DRAKON silhouette, Shalyto. | — |
| [drakonhub](../skills/drakonhub/SKILL.md) | ДРАКОН по тексту, проверка .drakon, маршрутов, модели и трасс исполнения. Build, render and check DrakonHub diagrams and finite models. Для генерации программы переходи к drakon-4-code. | — |
| [drakon-4-code](../skills/drakon-4-code/SKILL.md) | Управление из исполняемых ДРАКОН-схем, генерация JS или PHP, анализ переходов и проверка дрейфа. Compile DRAKON, audit hierarchy and test generated programs. Не применять к рисунку без исполняемого контракта. | [drakonhub](../skills/drakonhub/SKILL.md) |

## Реализация и стиль

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [conditions-and-results](../skills/conditions-and-results/SKILL.md) | Извлечь предикат с сохранением порядка вычисления, различать логический ответ, предметный исход и код процесса. Refactor conditions, boolean returns and exit codes. | — |
| [rwd-chain](../skills/rwd-chain/SKILL.md) | Построить цепочку RWD или разделить монолитную процедуру на шаги с общим отказом. Профили PHP и JS. | — |
| [naming](../skills/naming/SKILL.md) | Применить соглашения проекта об именах. Отдельный выбор венгерской нотации и значений в именах констант. Hungarian notation, constant naming. | — |

## Проверка

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [tdd-bugfix](../skills/tdd-bugfix/SKILL.md) | Исправить воспроизводимый дефект через тест на исходной версии, минимальную правку и рефакторинг. Use for a regression, failing behavior or bug fix. Для новой функции начни с требований. | — |
| [quality-tests](../skills/quality-tests/SKILL.md) | Проверять наблюдаемое поведение, переходы и запрещённые эффекты. При необходимости добавить встроенную диагностику TestPort и BIST. Behavioral testing and self-test design. | — |
| [proof-of-correctness](../skills/proof-of-correctness/SKILL.md) | Проверить локальное рассуждение о корректности по контракту, инварианту и границе доверия. Для полного перебора нужна модель. Correctness review. | — |
| [pluscal-tlc-model-checking](../skills/pluscal-tlc-model-checking/SKILL.md) | Проверить в PlusCal/TLC инварианты и живость ограниченной модели с конкуренцией, блокировками, повторами и dry-run. Model checking. | — |
| [drift-check](../skills/drift-check/SKILL.md) | Найти обещанные, но отсутствующие результаты и изменения за пределами задачи. Сверить спецификацию, код и документацию. Scope drift. | — |
| [independent-review](../skills/independent-review/SKILL.md) | Проверить самодостаточность плана или сравнить результат с эталоном. Различать независимое ревью и самопроверку. Fresh-context review, Gauntlet Loop. | — |

## Интерфейс и игры

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [game-ui-probe](../skills/game-ui-probe/SKILL.md) | Проверить в браузере видимость, геометрию, камеру и ввод по наблюдаемым кадрам. Game and web UI testing. | — |

## Работа агента

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [ru-psychoagent](../skills/ru-psychoagent/SKILL.md) | Проектировать контур восприятия, планирования, действия и обратной связи агента. Agent architecture. | — |
| [agent-token-budget](../skills/agent-token-budget/SKILL.md) | Ограничить контекст агентной сессии, измерить расход или сократить текст с сохранением требований и доказательств. Context budget, token economy. | — |

<details>
<summary>Окружение (3)</summary>

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [orca-ade](../extensions/orca-ade/SKILL.md) | Работа в Orca ADE через CLI при явном выборе этой среды. Терминалы, worktree и согласованные задачи исполнителей. Orca workspace. | — |
| [browser-background](../extensions/browser-background/SKILL.md) | Работа в фоновом окне только при использовании Orca computer. Не активируй для других браузерных инструментов. | [orca-ade](../extensions/orca-ade/SKILL.md) |
| [mail-vpn-smtp](../extensions/mail-vpn-smtp/SKILL.md) | Разобрать сбой собственного почтового клиента при работающем VPN по настройкам и сообщениям клиента. Только для явно запрошенной поддержки почты. Thunderbird SMTP. | — |

</details>

<details>
<summary>Предметные расширения (4)</summary>

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [casual-game-graphics](../skills/casual-game-graphics/SKILL.md) | Улучшить отклик, читаемость и визуальные эффекты казуальной браузерной игры. Casual game graphics. | — |
| [architecture-decomposition](../skills/architecture-decomposition/SKILL.md) | Декомпозировать растущий проект на модули, подсистемы и иерархии ДРАКОН; проверять размер авторских файлов, владение и направленные зависимости. | [state-design](../skills/state-design/SKILL.md) |
| [ui-component-design](../skills/ui-component-design/SKILL.md) | Проектировать интерфейс из небольших компонентов, генерировать HTML из декларативной структуры, связывать события с ДРАКОН, отделять CSS и JS. | [architecture-decomposition](../skills/architecture-decomposition/SKILL.md), [game-ui-probe](../skills/game-ui-probe/SKILL.md) |
| [architecture-migration](../skills/architecture-migration/SKILL.md) | Безопасно заменить архитектуру существующего проекта по одной подсистеме, сохраняя поведение, проверяемые контракты, историю и возможность отката. | [architecture-decomposition](../skills/architecture-decomposition/SKILL.md), [spec-first-engineering](../skills/spec-first-engineering/SKILL.md), [drakon-4-code](../skills/drakon-4-code/SKILL.md), [quality-tests](../skills/quality-tests/SKILL.md) |

</details>

<details>
<summary>Совместимость (15)</summary>

| Навык | Когда использовать | Зависимости |
|---|---|---|
| [spec-driven-dev](../skills/spec-driven-dev/SKILL.md) | Прежнее имя для шаблона спецификации и проверки связей требований с критериями приёмки. | [spec-first-engineering](../skills/spec-first-engineering/SKILL.md) |
| [altitude-prompt](../skills/altitude-prompt/SKILL.md) | Прежнее имя для раздела «Цель задачи» в software-design. | [software-design](../skills/software-design/SKILL.md) |
| [depth-prompt](../skills/depth-prompt/SKILL.md) | Прежнее имя для раздела «Глубина проверки» в software-design. | [software-design](../skills/software-design/SKILL.md) |
| [range-prompt](../skills/range-prompt/SKILL.md) | Прежнее имя для раздела «Охват задачи» в software-design. | [software-design](../skills/software-design/SKILL.md) |
| [spaghetti-rwd](../skills/spaghetti-rwd/SKILL.md) | Прежнее имя для разбора монолитной процедуры по правилам rwd-chain. | [rwd-chain](../skills/rwd-chain/SKILL.md) |
| [constant-naming-convention](../skills/constant-naming-convention/SKILL.md) | Прежнее имя для раздела «Имена констант» в naming. | [naming](../skills/naming/SKILL.md) |
| [hungarian-notation](../skills/hungarian-notation/SKILL.md) | Прежнее имя для раздела «Типовые префиксы» в naming. | [naming](../skills/naming/SKILL.md) |
| [token-economy](../skills/token-economy/SKILL.md) | Прежнее имя для раздела «Сокращение текста» в agent-token-budget. | [agent-token-budget](../skills/agent-token-budget/SKILL.md) |
| [self-test-design](../skills/self-test-design/SKILL.md) | Прежнее имя для раздела «Встроенная диагностика» в quality-tests. | [quality-tests](../skills/quality-tests/SKILL.md) |
| [elephant-goldfish-review](../skills/elephant-goldfish-review/SKILL.md) | Прежнее имя для раздела «Ревью плана» в independent-review. | [independent-review](../skills/independent-review/SKILL.md) |
| [gauntlet-loop](../skills/gauntlet-loop/SKILL.md) | Прежнее имя для раздела «Сравнение с эталоном» в independent-review. | [independent-review](../skills/independent-review/SKILL.md) |
| [explicit-boolean-returns](../skills/explicit-boolean-returns/SKILL.md) | Прежнее имя для раздела «Смысл результата» в conditions-and-results. | [conditions-and-results](../skills/conditions-and-results/SKILL.md) |
| [if-condition-refactor](../skills/if-condition-refactor/SKILL.md) | Прежнее имя для раздела «Извлечение предиката» в conditions-and-results. | [conditions-and-results](../skills/conditions-and-results/SKILL.md) |
| [state-machine-if-improves-understanding](../skills/state-machine-if-improves-understanding/SKILL.md) | Прежнее имя для раздела «Выбор автомата» в state-design. | [state-design](../skills/state-design/SKILL.md) |
| [noosphere](../skills/noosphere/SKILL.md) | Прежнее имя для раздела «Общее состояние ns» в state-design. | [state-design](../skills/state-design/SKILL.md) |

</details>
