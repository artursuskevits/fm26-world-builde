"""Semantic diff, patch extraction and patch application for FM26 editor exports.

semantic_diff(a, b)  -> what objects/properties/list-ops were added / removed / changed (normalised).
make_patch(a, b)     -> the change records present in b but not in a (multiset of normalised signatures, order kept).
apply_patch(target, patch) -> new XML text: target + the patch records, fresh random ids, target's version/newline style.
"""
import json
import random
from collections import Counter

from . import xmlmodel as X


# ---------- semantic diff ----------
def semantic_diff(a, b):
    sa, sb = X.effective_state(a), X.effective_state(b)
    out = {"objects_added": [], "objects_removed": [], "props_added": [], "props_removed": [], "props_changed": [],
           "list_ops_added": [], "list_ops_removed": []}
    for k in sorted(set(sb.created) - set(sa.created)):
        out["objects_added"].append({"table": k[0], "uid": k[1], "unique_id": k[1] & 0xFFFFFFFF})
    for k in sorted(set(sa.created) - set(sb.created)):
        out["objects_removed"].append({"table": k[0], "uid": k[1], "unique_id": k[1] & 0xFFFFFFFF})
    for k in sorted(set(sb.props) - set(sa.props)):
        out["props_added"].append({"key": list(k), "what": X.describe(k), "new": X.val_short(sb.props[k])})
    for k in sorted(set(sa.props) - set(sb.props)):
        out["props_removed"].append({"key": list(k), "what": X.describe(k), "old": X.val_short(sa.props[k])})
    for k in sorted(set(sa.props) & set(sb.props)):
        if sa.props[k] != sb.props[k]:
            out["props_changed"].append({"key": list(k), "what": X.describe(k), "old": X.val_short(sa.props[k]), "new": X.val_short(sb.props[k])})
    for k in sorted(set(sa.list_ops) | set(sb.list_ops)):
        la, lb = Counter(sa.list_ops.get(k, [])), Counter(sb.list_ops.get(k, []))
        for v in (lb - la).elements():
            out["list_ops_added"].append({"key": list(k), "what": X.describe(k), "op": X.val_short(v)})
        for v in (la - lb).elements():
            out["list_ops_removed"].append({"key": list(k), "what": X.describe(k), "op": X.val_short(v)})
    out["summary"] = {k: len(v) for k, v in out.items() if isinstance(v, list)}
    return out


def diff_text(d):
    lines = []
    for sect in ("objects_added", "objects_removed", "props_added", "props_removed", "props_changed", "list_ops_added", "list_ops_removed"):
        for e in d[sect]:
            if sect.startswith("objects"):
                lines.append(f"{sect[8:]:>8} OBJECT table {e['table']} id {e['unique_id']}")
            elif sect == "props_changed":
                lines.append(f" changed {e['what']}: {e['old']}  ->  {e['new']}")
            elif sect.startswith("props"):
                lines.append(f"{sect[6:]:>8} {e['what']}: {e.get('new', e.get('old'))}")
            else:
                lines.append(f"{sect[9:]:>8} LIST-OP {e['what']}: {e['op']}")
    return "\n".join(lines) if lines else "(no semantic differences)"


# ---------- patches ----------
def make_patch(a, b):
    """Records of b not accounted for in a (multiset diff on normalised signatures, b's order kept)."""
    have = Counter(r.signature() for r in a.records)
    patch = []
    for r in b.records:
        s = r.signature()
        if have[s] > 0:
            have[s] -= 1
            continue
        patch.append({
            "table": r.table, "uid": r.uid, "prop": r.prop, "fourcc": X.fourcc(r.prop),
            "new": X.val_to_json(r.new), "odvl": X.val_to_json(r.odvl) if r.odvl is not None else None,
            "flags": list(r.flags),
        })
    return {"format": "fm26wb-patch-1", "records": patch}


def apply_patch(target, patch, seed=1):
    """Append patch records to target export text. Returns new XML text (target untouched on disk)."""
    rng = random.Random(seed)
    version = target.header.get("version", "3733")
    nl = target.newline
    chunks = []
    for p in patch["records"]:
        lines = ["\t\t<record>",
                 f'\t\t\t<integer id="database_table_type" value="{p["table"]}"/>',
                 f'\t\t\t<large id="db_unique_id" value="{p["uid"]}"/>',
                 f'\t\t\t<unsigned id="property" value="{p["prop"]}"/>',
                 X.val_xml(X.val_from_json(p["new"]), "new_value", 3),
                 f'\t\t\t<integer id="version" value="{version}"/>',
                 f'\t\t\t<integer id="db_random_id" value="{rng.randrange(1, 2**31)}"/>']
        if p["odvl"] is not None:
            lines.append(X.val_xml(X.val_from_json(p["odvl"]), "odvl", 3))
        lines += [f'\t\t\t<boolean id="{f}" value="true"/>' for f in p["flags"]]
        lines.append("\t\t</record>")
        chunks.append("\n".join(lines))
    block = "\n".join(chunks).replace("\n", nl)
    text = target.text
    marker_open = '<list id="db_changes"/>'
    if marker_open in text:
        return text.replace(marker_open, f'<list id="db_changes">{nl}{block}{nl}\t</list>', 1)
    start = text.index('<list id="db_changes">')
    close = text.index(f"{nl}\t</list>", start)
    return text[:close] + (nl if text[start:close].strip().endswith("</record>") else "") + block + text[close:]


def load_patch(path):
    from pathlib import Path
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(obj, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1, ensure_ascii=True)
