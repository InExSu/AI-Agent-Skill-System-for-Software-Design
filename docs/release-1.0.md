# Версия 1.0.0

[Релиз на GitHub](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/releases/tag/v1.0.0) · [Исходники в ZIP](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/archive/refs/tags/v1.0.0.zip) · [Установка](../README.md)

Система помогает выбрать порядок работы, пройти маршрут ДРАКОН по шагам
и вернуться к задаче после перерыва. В версии 1.0.0 можно закрепить инструкции
на всю задачу и проверять открытые блокировки перед завершением.

## Что изменилось после RC

- [PR №9](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/9) добавил `install --pin`, `next` и
  `resume --report-out`. В [проверенной версии cd5ed43](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52111522278)
  при сохранении без `--blocker` можно было случайно сбросить блокировку.
- [PR №10](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/10) сохраняет блокировки до явного снятия
  через `--resolve-blocker`. Итоговая команда `check` проверяет всю
  контрольную точку. Временный файл теста DSL вынесен за пределы установки.
- [PR №11](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/11) добавил `verify.py --pin`.
  Команда проверяет выбранную версию во временном каталоге и повторяет
  установку по тому же SHA.

## Установка и переход с RC

В клоне версии 1.0.0 [закрепите инструкции](pinning.md) для новой задачи.

```sh
python3 design.py install --pin v1.0.0 --target "$HOME/task-a/skills"
```

Начатую задачу продолжайте на прежней версии. В версиях без `--resolve-blocker`
повторяйте все открытые блокировки при каждом сохранении. При смене инструкций
заново сверьте свидетельства и явно перенесите нерешённые блокировки
в [новую контрольную точку](handoff.md).

## Проверки перед выпуском

Для [62fa51b](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/62fa51b920bcbc76bbeacdabd2500c9d22e83347)
после слияния PR №11 прошёл [CI с PHP](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52117844033).
Проверку стабильной версии можно повторить из клона с локальным тегом.
Требуются Git, Python 3.11+, Node.js 24 и для прогона с PHP — PHP 8.3+ CLI
с `proc_open`. Без PHP опустите флаг `--php`.

```sh
python3 verify.py --pin v1.0.0 --php
```

На [831a64d](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/831a64d12b7ddba0ea64c2235aadc2c321cccd88)
после PR №10 выполнены следующие проверки.

| Проверка | Результат |
|---|---|
| [GitHub Actions на main](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52115572644) | `python3 verify.py --php` прошёл |
| Локальная установка по SHA | Python 3.12.16 и Node.js 24.24.0. `python3 catalog.py --check` и `python3 verify.py` прошли. Повторная установка сохранила ссылку и содержимое копии |
| Сравнение с RC | Совпали 200 маршрутов и 400 шаблонов отчётов v1 и v2. Покрыты все 22 действия |
| [Прерывание записи](../tests/test_recovery.py) | При остановке процесса перед заменой файла восстановлена предыдущая точка. В журнале имитации осталась одна запись ORDER-17 |
| Локальный ZIP из Git | Все 275 файлов совпали с закреплённой копией. В [примере заказа](order.md) после восстановления четырёх шагов и снятия блокировки открыт пятый шаг `hierarchy`. Итоговая проверка восьми шагов прошла |

В локальном сценарии контрольную точку записывал один процесс.
Внешние действия имитировались. Потеря питания, одновременная запись из разных процессов,
передача между агентами, реальные сервисы и интерфейсы DrakonHub Desktop
и VS Code не проверялись. Хеши подтверждают согласованность инструкций
и целостность файлов. Фактическое выполнение внешней операции сверяют
отдельно по её идентификатору.

## Состав

- 19 основных навыков, 4 расширения, 15 совместимых псевдонимов.
  [Каталог](catalog.md) и [решения по объединению](skill-boundaries.md).
- Маршрут задают [DSL](../system/route.dsl), [семантика](../system/route.model.json),
  [условия шагов](../system/actions.json), [контракт](../system/requirements.md).
  Порядок шагов по-прежнему задаёт ДРАКОН.
- [Общие правила](policy.md), [владение данными](../skills/state-design/SKILL.md),
  [короткий силуэт](../skills/drakon-silhouette/SKILL.md),
  [иерархическая генерация](../skills/drakon-4-code/SKILL.md).
- [Свидетельства v1/v2 и checkpoint](evidence-contract.md), [сохранение и восстановление](handoff.md),
  [установка и миграция](migration.md). Целостность отчёта и независимое
  подтверждение остаются различными уровнями.

## История RC

Тег [v1.0.0-rc.1](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/releases/tag/v1.0.0-rc.1) опубликован 27 декабря 2026 года
на [коммите 591f937](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/591f9370f8b2cb27bfd21b8c442886d6df54bc75).
[Штатный CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52078615400) прошёл.
На дату RC отдельная проверка восстановления после прерывания ещё
не проводилась. Проверки 831a64d относятся к более поздней ревизии.

| Этап | Результат | Свидетельство |
|---|---|---|
| 1 | Интеграция checkpoint/resume, цель задачи, один снимок и проверка структуры | [PR №5](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/5), [merge f91e5cf](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/f91e5cf251a81afbcc3dae7a830be6f345cfb402), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077127252) |
| 2 | Границы навыков и опциональная графика без смены старого пути | [PR №6](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/6), [merge b57634e](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/b57634e6e1d00ba4ad577545967c76920bb80257), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077508807) |
| 3 | Устранение противоречий и сокращение основного контекста силуэта | [PR №7](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/7), [merge dde6eac](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/commit/dde6eacaf16923924dec0ce01d61bfbdd6741e4a), [автоматический CI](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52077892206) |
| 4–6 | Контракт передачи, отпечаток инструкций, документация и ограничения | [PR №8](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/pull/8), [проверка коммита слияния](https://github.com/InExSu/AI-Agent-Skill-System-for-Software-Design/actions/runs/52078615400) |
