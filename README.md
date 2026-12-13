# Хакатон «2 chairs of truth» — черновики

13.12.2026, черновик для обсуждения. План и решения — [2-chairs-of-truth.md](2-chairs-of-truth.md).

| Файл | Что это |
|---|---|
| [skill/two-chairs/SKILL.md](skill/two-chairs/SKILL.md) | Скилл: шаги 0–6, режимы researcher и automatic, формат `two-chairs.json` |
| [skill/two-chairs/scripts/prepare.py](skill/two-chairs/scripts/prepare.py) | Находит спеку, перечисляет объявления и пути запросов, ищет устаревшие ссылки спеки |
| [skill/two-chairs/scripts/render.py](skill/two-chairs/scripts/render.py) | JSON → `two-chairs-report.md`; проверяет цитаты по файлам, `match` без цитаты → «проверить» |
| [bench/score.py](bench/score.py) | Полнота, точность, верный статус, ложные тревоги; `--csv` — строка в общую таблицу |
| [bench/bare-prompt.md](bench/bare-prompt.md) | Промпт голой модели для сравнения (тот же формат ответа) |
| [bench/example/](bench/example/) | Учебная фича `Charts`: 4 расхождения, 1 настоящее, 1 контрольная правка; `answers.json`, пример отчёта |

## Запуск на учебной фиче

Скрипты — Python 3.9+, только стандартная библиотека. На этом Mac проверено с системным `python3` 3.9.6.

```bash
cd bench/example
```

```bash
python3 ../../skill/two-chairs/scripts/prepare.py Charts --out out/two-chairs-prepare.json
```

Дальше агент пишет `out/two-chairs.json` по шагам SKILL.md. Чтобы проверить скрипты без агента,
возьмите пример отчёта, написанный руками:

```bash
cp sample-report.json out/two-chairs.json
```

```bash
python3 ../../skill/two-chairs/scripts/render.py out/two-chairs.json
```

```bash
python3 ../score.py answers.json out/two-chairs.json --csv out/results.csv
```

Прогон на примере отчёта 13.12.2026:
- полнота 0,80 (4 из 5);
- точность 0,67;
- статус верный 1,00;
- ложных тревог 1;
- лишних находок 1;
- `render.py` пометил «проверить» единственный `match` с выдуманной цитатой.

Числа совпали с ожидаемыми, посчитанными вручную.

## Как сделать кейс для бенчмарка

1. Взять фичу, где спека и код сходятся (или разметить, где не сходятся — это строки `natural`).
2. Внести 2–4 мутации из таблицы в плане (раздел 3), каждую записать в `answers.json`:
   `file` — имя файла, `line` — строка после правки, `expect` — какие статусы считаются верными.
3. Добавить 1–2 контрольные правки без смены поведения (`"type": "control"`).
4. Прогнать скилл и голую модель, затем `score.py answers.json <отчёты…> --csv results.csv`.

Находка относится к ближайшей мутации в том же файле: в коде ±5 строк, в спеке ±1 строка.
Файлы сравниваются по имени, без пути.

## Не проверено

- Где GigaCode ищет скиллы (`.gigacode/skills/two-chairs/`?) и может ли скилл запускать свои скрипты.
- Как скилл узнаёт свою папку: в SKILL.md стоит `SKILL_DIR`, модель должна подставить путь сама.
- Работа Qwen по SKILL.md: агент на нём ни разу не запускался. Проверены только скрипты, на примере отчёта, написанном руками.
- Есть ли `python3` на рабочих ноутбуках. На маках с Xcode обычно есть, но это не проверено.
- Шаг 0 (Jira MCP → папка) и шаг 6 (Confluence, diff, журнал) пока описаны только словами.
