# Предварительный выпуск 1.0

[Версия v1.0.0-rc.1](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/releases/tag/v1.0.0-rc.1) опубликована 27 декабря 2026 года.
Тег указывает на [коммит 591f937](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/591f9370f8b2cb27bfd21b8c442886d6df54bc75).
Для этой ревизии [проверка на main](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52078615400) прошла.
Кандидат содержит исходники на момент выпуска. Дальнейшие изменения в ветке разработки в тег не входят.

Цель подготовки: простой spec-first маршрут, автоматное программирование
Шалыто, ДРАКОН как источник порядка, общие контракты и передача работы
без повторных внешних эффектов. Метрика количества навыков не заменяет
качество решений. Версия ещё не объявлена стабильной.

## Состав

- 19 основных навыков, 4 расширения, 15 совместимых псевдонимов.
  [Каталог](catalog.md) и [решения по объединению](skill-boundaries.md).
- Источники маршрута: [DSL](../system/route.dsl), [семантика](../system/route.model.json),
  [условия шагов](../system/actions.json), [контракт](../system/requirements.md).
  Граф и кодогенераторы остались прежними; новый диспетчер не введён.
- [Общие правила](policy.md), [владение данными](../skills/state-design/SKILL.md),
  [короткий силуэт](../skills/drakon-silhouette/SKILL.md),
  [иерархическая генерация](../skills/drakon-4-code/SKILL.md).
- [Свидетельства v1/v2 и checkpoint](evidence-contract.md), [команды передачи работы](handoff.md),
  [установка и миграция](migration.md). Целостность отчёта и независимое
  подтверждение остаются различными уровнями.

## Сохранённые этапы

| Этап | Результат | Свидетельство |
|---|---|---|
| 1 | Интеграция checkpoint/resume, цель задачи, один снимок и проверка структуры | [PR №5](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/5), [merge f91e5cf](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/f91e5cf251a81afbcc3dae7a830be6f345cfb402), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077127252) |
| 2 | Границы навыков и опциональная графика без смены старого пути | [PR №6](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/6), [merge b57634e](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/b57634e6e1d00ba4ad577545967c76920bb80257), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077508807) |
| 3 | Устранение противоречий и сокращение основного контекста силуэта | [PR №7](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/7), [merge dde6eac](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/dde6eacaf16923924dec0ce01d61bfbdd6741e4a), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077892206) |
| 4–6 | Контракт передачи, отпечаток инструкций, документация и ограничения | [PR №8](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/8), [проверка коммита слияния](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52078615400) |

## Границы проверки на дату выпуска

При подготовке RC ручные испытания, межагентные эксперименты и испытания на сторонних
проектах не проводились по ограничению задания. Существующий CI и тесты
сохранены; успешные перечисленные прогоны штатного CI подтверждают только
его существующие сценарии на указанных ревизиях. Это не независимая
проверка новых команд checkpoint/resume. В частности, сохранение при аварии,
перенос артефактов между машинами, реальная координация нескольких
исполнителей и идемпотентность внешних сервисов не доказаны.

Хеш плана подтверждает согласованность с локальными инструкциями,
а хеш артефакта — целостность байтов. Они не подтверждают доверенного автора,
правильность требования или фактическую операцию. Для изменения цели,
ревизии или плана требуется сверка, а не перенос старого статуса passed.
Локальные примеры не доказывают пригодность произвольного проекта,
внешнего сервиса, настоящего DrakonHub Desktop или среды агента.

## Перед стабильным выпуском

- Сверить точную ревизию, результаты проверок и открытые ограничения.
- На выбранной ревизии повторить [локальную проверку восстановления](handoff.md). Сценарий добавлен после RC и охватывает остановку процесса до замены файла.
- Публиковать стабильную версию только по отдельному решению владельца.
