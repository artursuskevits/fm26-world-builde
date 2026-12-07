"""CLI: py -3.14 -I src/fm26wb/cli.py <cmd> ...   (run from project root; uses src on sys.path)

  diff A.xml B.xml [--json]            semantic diff (service fields / ids / order normalised)
  patch-make A.xml B.xml -o p.json     records present in B but not in A
  patch-apply TARGET.xml p.json -o OUT.xml    append patch to a *copy* (never edits TARGET)
  catalog-add ID BASELINE MODIFIED [--note TEXT]
  catalog-verify
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fm26wb import catalog, xmldiff as D, xmlmodel as X  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("diff"); p.add_argument("a"); p.add_argument("b"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("patch-make"); p.add_argument("a"); p.add_argument("b"); p.add_argument("-o", required=True)
    p = sub.add_parser("patch-apply"); p.add_argument("target"); p.add_argument("patch"); p.add_argument("-o", required=True)
    p = sub.add_parser("catalog-add"); p.add_argument("id"); p.add_argument("baseline"); p.add_argument("modified"); p.add_argument("--note", default="")
    sub.add_parser("catalog-verify")
    a = ap.parse_args(argv)
    if a.cmd == "diff":
        d = D.semantic_diff(X.parse(a.a), X.parse(a.b))
        print(json.dumps(d, indent=1) if a.json else D.diff_text(d))
    elif a.cmd == "patch-make":
        D.save_json(D.make_patch(X.parse(a.a), X.parse(a.b)), a.o)
    elif a.cmd == "patch-apply":
        if Path(a.o).resolve() == Path(a.target).resolve():
            sys.exit("refusing to overwrite the target; choose another -o")
        Path(a.o).write_bytes(D.apply_patch(X.parse(a.target), D.load_patch(a.patch)).encode("utf-8"))
    elif a.cmd == "catalog-add":
        print(json.dumps(catalog.add(a.id, a.baseline, a.modified, a.note), indent=1))
    elif a.cmd == "catalog-verify":
        res = catalog.verify()
        for name, g_ok, r_ok in res:
            print(f"{name:32} stored-generated==modified:{g_ok}  regenerated-from-patch==modified:{r_ok}")
        sys.exit(0 if all(g and r for _, g, r in res) else 1)


if __name__ == "__main__":
    main()
