#!/usr/bin/env python3
"""two-chairs.json -> two-chairs-report.md, с проверкой цитат по файлам.

python3 render.py ВЫХОД/two-chairs.json [--out ФАЙЛ.md]
Цитата (evidence) засчитана, если она дословно есть в файле code_ref в пределах ±3 строк.
`match` без подтверждённой цитаты в отчёте становится «проверить».
"""
import argparse
import datetime
import json
import os
import sys

STATUS = {"match": "совпадает", "mismatch": "расходится", "missing": "не реализовано"}
NEAR = 3


def split_ref(ref):
    if not ref or ":" not in ref:
        return ref or "", None
    path, _, line = ref.rpartition(":")
    return path, int(line) if line.isdigit() else None


def find_file(path, area):
    if not path:
        return None
    for cand in (os.path.join(area, path), path):
        if os.path.isfile(cand):
            return cand
    base = os.path.basename(path)
    for root, dirs, files in os.walk(area):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if base in files:
            return os.path.join(root, base)
    return None


def verify(item, area):
    """True — цитата найдена рядом с указанной строкой."""
    evidence = (item.get("evidence") or "").strip().strip("`")
    path, line = split_ref(item.get("code_ref"))
    real = find_file(path, area)
    if len(evidence) < 5 or not real or line is None:  # «}» или «let» ничего не доказывают
        return False
    with open(real, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    lo, hi = max(0, line - 1 - NEAR), min(len(lines), line + NEAR)
    return any(evidence in l for l in lines[lo:hi])


def cell(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--out")
    args = ap.parse_args()

    with open(args.report, encoding="utf-8") as f:
        r = json.load(f)
    area = r.get("area") or "."
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.report)), "two-chairs-report.md")

    items = r.get("items", [])
    counts = {"match": 0, "mismatch": 0, "missing": 0, "check": 0}
    rows, unverified = [], 0
    for it in items:
        st = it.get("status")
        if st not in STATUS:
            sys.exit("неизвестный статус %r у %s" % (st, it.get("id")))
        ok = verify(it, area) if it.get("code_ref") else None
        unverified += ok is False
        label = STATUS[st]
        if st == "match" and not ok:
            label, st = "проверить: цитата не подтверждена", "check"
        counts[st] += 1
        rows.append("| %s | %s (%s) | %s | %s | %s | %s | %s |" % (
            cell(it.get("id")), cell(it.get("requirement")), cell(it.get("spec_ref")), label,
            cell(it.get("code_ref")), cell(it.get("evidence")),
            {True: "да", False: "нет", None: "—"}[ok], cell(it.get("note"))))

    uns, stale, edits = r.get("unspecified", []), r.get("stale_refs", []), r.get("edits", [])

    md = ["# Сверка спеки и кода: %s%s" % (os.path.basename(area.rstrip("/")),
                                          " (%s)" % r["task"] if r.get("task") else ""),
          "",
          "%s · режим %s · модель %s · спека: %s · область: `%s`" % (
              datetime.date.today().isoformat(), r.get("mode", "researcher"), r.get("model", "unknown"),
              ", ".join(r.get("spec", [])) or "нет", area),
          "",
          "## Заключение",
          "",
          "Требований %d: совпадает %d, расходится %d, не реализовано %d, проверить %d. "
          "Нет в спеке: %d. Устаревших ссылок: %d. Цитат не подтверждено скриптом: %d." % (
              len(items), counts["match"], counts["mismatch"], counts["missing"], counts["check"],
              len(uns), len(stale), unverified),
          "",
          cell(r.get("summary")),
          "",
          "## Требование → реализация",
          "",
          "| ID | Спека | Статус | Код | Доказательство | Цитата найдена | Примечание |",
          "|---|---|---|---|---|---|---|"]
    md += rows
    md += ["", "## Нет в спеке", ""]
    md += ["- `%s` — %s. %s" % (u.get("code_ref"), u.get("what"), u.get("note", "")) for u in uns] or ["Нет."]
    md += ["", "## Устаревшие ссылки спеки", ""]
    md += ["- %s: `%s` — %s" % (s.get("spec_ref"), s.get("ref"), s.get("note", "")) for s in stale] or ["Нет."]
    if r.get("mode") == "automatic" or edits:
        md += ["", "## Журнал правок", "", "| # | Что | Сторона | Где | Основание |", "|---|---|---|---|---|"]
        md += ["| %d | %s | %s | %s | %s |" % (i, cell(e.get("what")), cell(e.get("side")),
                                              cell(e.get("where")), cell(e.get("basis")))
               for i, e in enumerate(edits, 1)] or ["| — | правок нет | | | |"]

    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("отчёт: %s | не подтверждено цитат: %d" % (out, unverified))


if __name__ == "__main__":
    main()
