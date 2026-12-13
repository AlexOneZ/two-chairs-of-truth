#!/usr/bin/env python3
"""Оценка отчётов two-chairs по ответам кейса.

python3 score.py answers.json report1.json [report2.json ...] [--csv results.csv]

Находка — пункт items со статусом mismatch/missing, запись unspecified или stale_refs.
Находка относится к ближайшей мутации в том же файле (по имени файла):
строка кода ±5, строка спеки (.md) ±1. Одна находка — одна мутация.
"""
import argparse
import csv
import json
import os

TOL_CODE, TOL_SPEC = 5, 1


def loc(ref):
    if not ref or ":" not in ref:
        return None
    path, _, line = ref.rpartition(":")
    return (os.path.basename(path), int(line)) if line.isdigit() else None


def findings(report):
    out = []
    for it in report.get("items", []):
        if it.get("status") in ("mismatch", "missing"):
            out.append({"status": it["status"], "label": it.get("id", "?"),
                        "locs": [loc(it.get("code_ref")), loc(it.get("spec_ref"))]})
    for u in report.get("unspecified", []):
        out.append({"status": "unspecified", "label": u.get("what", "?"), "locs": [loc(u.get("code_ref"))]})
    for s in report.get("stale_refs", []):
        out.append({"status": "stale_ref", "label": s.get("ref", "?"), "locs": [loc(s.get("spec_ref"))]})
    return out


def nearest(f, mutations):
    best = None
    for m in mutations:
        tol = TOL_SPEC if m["file"].endswith(".md") else TOL_CODE
        for l in f["locs"]:
            if l and l[0] == m["file"] and abs(l[1] - m["line"]) <= tol:
                d = abs(l[1] - m["line"])
                if best is None or d < best[0]:
                    best = (d, m)
    return best[1] if best else None


def score(answers, report):
    muts = answers["mutations"]
    real = [m for m in muts if m["type"] != "control"]
    hits = {m["id"]: [] for m in muts}
    extra = []
    fs = findings(report)
    for f in fs:
        m = nearest(f, muts)
        (hits[m["id"]] if m else extra).append(f)

    found = [m for m in real if hits[m["id"]]]
    status_ok = [m for m in found if any(f["status"] in m["expect"] for f in hits[m["id"]])]
    matched = sum(len(hits[m["id"]]) for m in real)
    alarms = [m for m in muts if m["type"] == "control" and hits[m["id"]]]
    return {
        "recall": len(found) / len(real) if real else 0.0,
        "precision": matched / len(fs) if fs else 0.0,
        "status_ok": len(status_ok) / len(found) if found else 0.0,
        "false_alarms": len(alarms),
        "extra": extra,
        "found": found, "real": real, "hits": hits, "n_findings": len(fs),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answers")
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--csv")
    args = ap.parse_args()

    with open(args.answers, encoding="utf-8") as f:
        answers = json.load(f)
    rows = []
    for path in args.reports:
        with open(path, encoding="utf-8") as f:
            report = json.load(f)
        s = score(answers, report)
        print("\n== %s | модель %s | метод %s" % (path, report.get("model", "?"), report.get("method", "?")))
        for m in answers["mutations"]:
            got = s["hits"][m["id"]]
            if m["type"] == "control":
                mark = "ЛОЖНАЯ ТРЕВОГА" if got else "ок (не тронул)"
            elif not got:
                mark = "пропущено"
            else:
                ok = any(f["status"] in m["expect"] for f in got)
                mark = "найдено, статус %s" % ("верный" if ok else "неверный: " + got[0]["status"])
            print("  %-3s %-8s %-32s %s" % (m["id"], m["type"], "%s:%d" % (m["file"], m["line"]), mark))
        for f in s["extra"]:
            print("  лишняя находка (проверить руками): %s %s %s" % (f["status"], f["label"], f["locs"]))
        print("  полнота %.2f (%d/%d) | точность %.2f | статус верный %.2f | ложных тревог %d | лишних %d"
              % (s["recall"], len(s["found"]), len(s["real"]), s["precision"], s["status_ok"],
                 s["false_alarms"], len(s["extra"])))
        rows.append([answers.get("case", ""), report.get("model", ""), report.get("method", ""), path,
                     "%.3f" % s["recall"], "%.3f" % s["precision"], "%.3f" % s["status_ok"],
                     s["false_alarms"], len(s["extra"])])

    if args.csv:
        new = not os.path.exists(args.csv)
        with open(args.csv, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["case", "model", "method", "report", "recall", "precision",
                            "status_ok", "false_alarms", "extra"])
            w.writerows(rows)
        print("\nзаписано в %s: %d строк" % (args.csv, len(rows)))


if __name__ == "__main__":
    main()
