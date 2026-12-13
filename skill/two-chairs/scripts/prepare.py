#!/usr/bin/env python3
"""Подготовка к сверке: спека, файлы, объявления в коде, устаревшие ссылки спеки.

python3 prepare.py ОБЛАСТЬ [--spec ФАЙЛ] [--out ФАЙЛ.json]
Только стандартная библиотека, Python 3.9+.
"""
import argparse
import json
import os
import re
import subprocess
import sys

SPEC_NAMES = {"readme.md", "spec.md"}
SKIP_DIRS = {".git", "build", "DerivedData", "Pods", ".build", ".swiftpm"}
FILE_EXT = re.compile(r"\.(swift|md|json|plist|xib|storyboard|strings|xcstrings)$")

DECL = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*"
    r"(?:(?:public|internal|private|fileprivate|open|final|static|class|override|mutating|nonisolated|lazy)\s+)*"
    r"(class|struct|enum|protocol|actor|extension|func|case|let|var|typealias)\s+"
    r"([A-Za-z_][A-Za-z0-9_]*)"
)
PATH_LITERAL = re.compile(r'"([^"\s]*/[^"\s]*)"')
BACKTICK = re.compile(r"`([^`]+)`")
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")


def walk(area):
    for root, dirs, files in os.walk(area):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            yield os.path.join(root, name)


def find_spec(area):
    found = []
    for name in sorted(os.listdir(area)):
        low = name.lower()
        if low in SPEC_NAMES or low.endswith(".spec.md"):
            found.append(os.path.join(area, name))
    return found


def git_root(path):
    try:
        out = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def in_repo(root, needle, word):
    """Есть ли needle в коде остального репозитория (git grep по *.swift, не по спекам)."""
    if not root:
        return False
    cmd = ["git", "-C", root, "grep", "-q", "-F"] + (["-w"] if word else []) + [needle, "--", "*.swift"]
    return subprocess.run(cmd, capture_output=True).returncode == 0


def in_repo_files(root, basename):
    if not root:
        return False
    out = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True)
    return any(os.path.basename(p) == basename for p in out.stdout.splitlines())


def scan_code(area, swift_files):
    decls, paths = [], []
    for path in swift_files:
        rel = os.path.relpath(path, area)
        with open(path, encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                text = line.strip()
                if text.startswith("//"):
                    continue
                m = DECL.match(line)
                if m:
                    decls.append({"file": rel, "line": n, "kind": m.group(1),
                                  "name": m.group(2), "text": text[:120]})
                for p in PATH_LITERAL.findall(line):
                    paths.append({"file": rel, "line": n, "value": p})
    return decls, paths


def refs_in_spec(spec_path):
    """Ссылки спеки: `в обратных кавычках` и цели markdown-ссылок."""
    with open(spec_path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            for ref in BACKTICK.findall(line) + MD_LINK.findall(line):
                yield n, ref.strip()


def check_ref(ref, area, basenames, code_text, root):
    """None — ссылка жива; иначе (kind, note)."""
    if ref.startswith("http"):
        return None
    if FILE_EXT.search(ref):
        base = os.path.basename(ref)
        if base in basenames or in_repo_files(root, base):
            return None
        return "file", "файла нет ни в области, ни в репозитории"
    if "/" in ref:
        m = re.search(r"/[A-Za-z0-9_\-./{}]+", ref)
        if not m:
            return None
        path = m.group(0).split("?")[0].rstrip("/")
        if path in code_text or in_repo(root, path, word=False):
            return None
        return "endpoint", "путь %s не найден в коде" % path
    ident = re.sub(r"\(.*\)$", "", ref).split(".")[-1]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", ident):
        return None
    if not (ident[0].isupper() or "(" in ref or "." in ref):
        return None  # обычные слова в кавычках не проверяем
    if re.search(r"\b%s\b" % re.escape(ident), code_text) or in_repo(root, ident, word=True):
        return None
    return "identifier", "%s не найден в коде" % ident


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("area")
    ap.add_argument("--spec", action="append", default=[])
    ap.add_argument("--out")
    args = ap.parse_args()

    area = os.path.abspath(args.area)
    if not os.path.isdir(area):
        sys.exit("нет папки: %s" % area)
    out = args.out or os.path.join(area, "two-chairs-prepare.json")
    root = git_root(area)

    specs = [os.path.abspath(s) for s in args.spec] or find_spec(area)
    files = list(walk(area))
    swift = sorted(p for p in files if p.endswith(".swift"))
    basenames = {os.path.basename(p) for p in files}
    decls, paths = scan_code(area, swift)
    code_text = ""
    for p in swift:
        with open(p, encoding="utf-8", errors="replace") as f:
            code_text += f.read() + "\n"

    stale = []
    for spec in specs:
        spec_name = os.path.relpath(spec, area)
        for n, ref in refs_in_spec(spec):
            bad = check_ref(ref, area, basenames, code_text, root)
            if bad:
                stale.append({"spec_ref": "%s:%d" % (spec_name, n), "ref": ref,
                              "kind": bad[0], "note": bad[1]})

    result = {
        "area": area,
        "spec": [os.path.relpath(s, area) for s in specs],
        "files": [{"path": os.path.relpath(p, area), "is_test": "Tests" in p} for p in swift],
        "decls": decls,
        "paths": paths,
        "stale_refs": stale,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("спека: %s | swift-файлов: %d | объявлений: %d | путей: %d | устаревших ссылок: %d -> %s"
          % (", ".join(result["spec"]) or "НЕТ", len(swift), len(decls), len(paths), len(stale), out))


if __name__ == "__main__":
    main()
