"""Experiment catalog: experiments/<id>/{baseline.xml, modified.xml, diff.json, diff.txt, patch.json, generated.xml, meta.json}.

`add` computes semantic diff + patch, regenerates the modified state from the baseline with the patch (`generated.xml`)
and records whether generated == modified (effective state). `verify` re-checks every entry.
"""
import json
import shutil
import zlib
from pathlib import Path

from . import xmldiff as D
from . import xmlmodel as X

ROOT = Path(__file__).resolve().parent.parent.parent
EXP = ROOT / "experiments"


def same_state(a, b):
    sa, sb = X.effective_state(a), X.effective_state(b)
    return sa.props == sb.props and sa.list_ops == sb.list_ops and set(sa.created) == set(sb.created)


def add(exp_id, baseline, modified, note="", status="VERIFIED-editor-export", exp_root=EXP):
    d = Path(exp_root) / exp_id
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(baseline, d / "baseline.xml")
    shutil.copyfile(modified, d / "modified.xml")
    a, b = X.parse(d / "baseline.xml"), X.parse(d / "modified.xml")
    diff = D.semantic_diff(a, b)
    patch = D.make_patch(a, b)
    gen_text = D.apply_patch(a, patch, seed=zlib.crc32(exp_id.encode()) & 0xFFFF)
    (d / "generated.xml").write_bytes(gen_text.encode("utf-8"))
    g = X.parse(d / "generated.xml")
    ok = same_state(g, b)
    D.save_json(diff, d / "diff.json")
    (d / "diff.txt").write_text(D.diff_text(diff) + "\n", encoding="utf-8")
    D.save_json(patch, d / "patch.json")
    meta = {"id": exp_id, "note": note, "status": status, "baseline": Path(baseline).name, "modified": Path(modified).name,
            "records_baseline": len(a.records), "records_modified": len(b.records), "patch_records": len(patch["records"]),
            "generated_equals_modified": ok, "summary": diff["summary"]}
    D.save_json(meta, d / "meta.json")
    return meta


def verify(exp_root=EXP):
    results = []
    for d in sorted(Path(exp_root).glob("*/meta.json")):
        base = d.parent
        a, b, g = (X.parse(base / n) for n in ("baseline.xml", "modified.xml", "generated.xml"))
        regenerated = X.parse_text(D.apply_patch(a, D.load_patch(base / "patch.json"), seed=1))
        results.append((base.name, same_state(g, b), same_state(regenerated, b)))
    return results
