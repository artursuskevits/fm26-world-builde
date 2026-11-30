"""World Builder v1: config-driven FM26 db_changes XML generator with validation.

Config -> validate() -> build() -> XML text. No club-specific values live here.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SCHEMA = json.loads((ROOT / "schemas" / "fm26_schema.json").read_text("utf-8"))
KNOWN = json.loads((ROOT / "schemas" / "known_ids.json").read_text("utf-8"))
HI = SCHEMA["base_ref_multiplier"]


class ConfigError(Exception):
    pass


def fourcc(s):
    return int.from_bytes(s.encode("ascii"), "big")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def full_uid(obj):
    return (obj["random_id"] << 32) | obj["unique_id"]


# ---------- money ----------
def to_stored(val, cfg_currency, prop):
    """Convert a money value to the stored integer (GBP, weekly if prop says so)."""
    if isinstance(val, dict):
        amount, cur = val["amount"], val.get("currency", cfg_currency["input"])
        period = val.get("period", "week" if prop.get("weekly") else "once")
    else:
        amount, cur, period = val, "GBP", "week" if prop.get("weekly") else "once"
    if cur == "EUR":
        amount = amount / cfg_currency["eur_per_gbp"]
    elif cur != "GBP":
        raise ConfigError(f"unsupported currency {cur}")
    if prop.get("weekly"):
        if period == "month":
            amount = amount * 12 / 52
        elif period not in ("week",):
            raise ConfigError(f"wage budget needs period week|month, got {period}")
    return int(round(amount))


# ---------- validation ----------
def validate(cfg, schema=SCHEMA, known=KNOWN):
    """Return list of problem strings (empty = ok): duplicate ids, dangling refs, unknown props, bad ranges."""
    errs = []
    objs = cfg.get("objects", [])
    keys, seen_uid, seen_full = {}, {}, {}
    for o in objs:
        t = o.get("table")
        if t not in schema["tables"]:
            errs.append(f"object {o.get('key')}: unknown table {t}")
            continue
        if o["key"] in keys:
            errs.append(f"duplicate object key {o['key']}")
        keys[o["key"]] = o
        k = (t, o["unique_id"])
        if k in seen_uid:
            errs.append(f"ID CONFLICT: {t} unique_id {o['unique_id']} used by {seen_uid[k]} and {o['key']}")
        seen_uid[k] = o["key"]
        fu = full_uid(o)
        if fu in seen_full:
            errs.append(f"ID CONFLICT: full uid {fu} used by {seen_full[fu]} and {o['key']}")
        seen_full[fu] = o["key"]
        if o["unique_id"] in known.get("occupied", {}).get(t, []):
            errs.append(f"ID CONFLICT: {t} unique_id {o['unique_id']} already exists in base DB")
        if not (0 < o["random_id"] < 2**31):
            errs.append(f"object {o['key']}: random_id out of range")
        props = schema["tables"][t]["props"]
        for pk, pv in o.get("props", {}).items():
            if pk not in props:
                errs.append(f"object {o['key']}: unknown property {pk} for table {t}")
                continue
            kind = props[pk]["kind"]
            if kind == "objref":
                tgt = pv[1:] if isinstance(pv, str) and pv.startswith("@") else None
                if tgt is None or tgt not in keys_all(objs):
                    errs.append(f"DANGLING REF: {o['key']}.{pk} -> {pv}")
                elif keys_all(objs)[tgt]["table"] != props[pk]["target_table"]:
                    errs.append(f"WRONG TARGET TABLE: {o['key']}.{pk} -> {pv}")
            elif kind in ("nation", "city"):
                idv = str(pv.get("db_id")) if isinstance(pv, dict) else None
                if idv is None:
                    errs.append(f"{o['key']}.{pk}: expected {{'db_id': n}}")
                elif idv not in known.get(kind, {}):
                    errs.append(f"UNKNOWN BASE ID: {o['key']}.{pk} {kind} {idv} not in schemas/known_ids.json (look it up in the editor first)")
            elif kind == "int" and not isinstance(pv, int):
                errs.append(f"{o['key']}.{pk}: integer expected")
        for pk, p in props.items():
            if p.get("required") and pk not in o.get("props", {}):
                errs.append(f"object {o['key']}: missing required property {pk}")
        if t == "club":
            for lv in ("training_facilities", "youth_facilities", "youth_coaching", "youth_recruitment", "corporate_facilities"):
                v = o.get("props", {}).get(lv)
                if v is not None and not 0 <= v <= 20:
                    errs.append(f"{o['key']}.{lv}={v} outside 0..20")
            p = o.get("props", {})
            if p.get("min_attendance", 0) > p.get("max_attendance", 10**9):
                errs.append(f"{o['key']}: min_attendance > max_attendance")
    ops = schema["competition_ops"]
    for c in cfg.get("competition_changes", []):
        if c["op"] not in ops:
            errs.append(f"unknown competition op {c['op']}")
            continue
        if str(c["competition_id"]) not in known["competition"]:
            errs.append(f"UNKNOWN BASE ID: competition {c['competition_id']}")
        if str(c["old_team_id"]) not in known["team"]:
            errs.append(f"UNKNOWN BASE ID: team {c['old_team_id']}")
        nt = c["new_team"]
        if not (isinstance(nt, str) and nt.startswith("@") and nt[1:] in keys_all(objs) and keys_all(objs)[nt[1:]]["table"] == "club"):
            errs.append(f"DANGLING REF: competition change new_team {nt}")
    return errs


def keys_all(objs):
    return {o["key"]: o for o in objs}


# ---------- writing ----------
class Writer:
    def __init__(self, version, seed):
        self.v, self.rng, self.out = version, random.Random(seed), []

    def rid(self):
        return self.rng.randrange(1, 2**31)

    def record(self, tbl, uid, prop, value_xml, odvl_xml, flags=()):
        t = ["\t\t<record>",
             f'\t\t\t<integer id="database_table_type" value="{tbl}"/>',
             f'\t\t\t<large id="db_unique_id" value="{uid}"/>',
             f'\t\t\t<unsigned id="property" value="{prop}"/>', value_xml,
             f'\t\t\t<integer id="version" value="{self.v}"/>',
             f'\t\t\t<integer id="db_random_id" value="{self.rid()}"/>']
        if odvl_xml:
            t.append(odvl_xml)
        t += [f'\t\t\t<boolean id="{f}" value="true"/>' for f in flags]
        t.append("\t\t</record>")
        self.out.append("\n".join(t))


def _ref_xml(key, ref, db_id):
    return (f'\t\t\t<record id="new_value">\n\t\t\t\t<large id="{key}" value="{ref}"/>\n'
            f'\t\t\t\t<integer id="DBID" value="{db_id}"/>\n\t\t\t</record>')


def build(cfg, schema=SCHEMA, known=KNOWN, check=True):
    if check:
        errs = validate(cfg, schema, known)
        if errs:
            raise ConfigError("\n".join(errs))
    fmt, cur = cfg["format"], cfg["currency"]
    objs = keys_all(cfg["objects"])
    w = Writer(fmt["version"], seed=sum(full_uid(o) for o in cfg["objects"]) & 0xFFFFFFFF)
    for o in cfg["objects"]:
        tspec = schema["tables"][o["table"]]
        tbl, fu = tspec["table_type"], full_uid(o)
        v = ('\t\t\t<record id="new_value">\n'
             f'\t\t\t\t<integer id="database_table_type" value="{tbl}"/>\n'
             '\t\t\t\t<integer id="dcty" value="0"/>\n'
             f'\t\t\t\t<large id="db_unique_id" value="{fu}"/>\n\t\t\t</record>')
        w.record(55, 4294967297, fourcc("ADDR"), v, None, ["is_client_field"])
        for pk, p in tspec["props"].items():
            if pk not in o["props"]:
                continue
            val, pid, kind = o["props"][pk], fourcc(p["fourcc"]), p["kind"]
            flags = (["is_client_field"] if p.get("client") else []) + (["is_language_field"] if p.get("language") else [])
            if kind == "string":
                w.record(tbl, fu, pid, f'\t\t\t<string id="new_value" value="{esc(val)}"/>',
                         f'\t\t\t<string id="odvl" value="{esc(p["odvl"])}"/>', flags)
            elif kind in ("nation", "city"):
                db_id = val["db_id"]
                odvl = (f'\t\t\t<record id="odvl">\n\t\t\t\t<large id="Nnat" value="{p["odvl_nnat"] * HI}"/>\n\t\t\t</record>'
                        if kind == "nation" else '\t\t\t<null id="odvl"/>')
                w.record(tbl, fu, pid, _ref_xml(p["refkey"], db_id * HI, db_id), odvl, flags)
            elif kind == "objref":
                tgt = objs[val[1:]]
                w.record(tbl, fu, pid, _ref_xml(p["refkey"], full_uid(tgt), tgt["unique_id"]), '\t\t\t<null id="odvl"/>', flags)
            else:
                num = to_stored(val, cur, p) if kind == "money" else val
                if "enable" in p:
                    e = p["enable"]
                    w.record(tbl, fu, pid, f'\t\t\t<{e["tag"]} id="new_value" value="{e["value"]}"/>', '\t\t\t<null id="odvl"/>', flags)
                odvl = '\t\t\t<null id="odvl"/>' if p["odvl"] is None else f'\t\t\t<integer id="odvl" value="{p["odvl"]}"/>'
                w.record(tbl, fu, pid, f'\t\t\t<integer id="new_value" value="{num}"/>', odvl, flags)
    for c in cfg.get("competition_changes", []):
        spec = schema["competition_ops"][c["op"]]
        new_full = full_uid(objs[c["new_team"][1:]])
        v = ('\t\t\t<record id="new_value">\n'
             f'\t\t\t\t<integer id="lsop" value="{spec["list_op"]}"/>\n'
             '\t\t\t\t<record id="value">\n'
             '\t\t\t\t\t<record id="new_value">\n'
             f'\t\t\t\t\t\t<large id="{spec["elem_key"]}" value="{new_full}"/>\n'
             '\t\t\t\t\t</record>\n'
             '\t\t\t\t\t<record id="odvl">\n'
             f'\t\t\t\t\t\t<large id="{spec["elem_key"]}" value="{c["old_team_id"] * HI}"/>\n'
             '\t\t\t\t\t</record>\n'
             '\t\t\t\t</record>\n'
             '\t\t\t</record>')
        w.record(spec["table_type"], c["competition_id"] * HI, fourcc(spec["fourcc"]), v, None)
    head = '<record>\n\t<list id="verf"/>\n\t<list id="db_changes">\n'
    tail = ('\n\t</list>\n\t<integer id="EDvb" value="1"/>\n\t<string id="EDfb" value=""/>\n'
            f'\t<integer id="version" value="{fmt["version"]}"/>\n'
            f'\t<integer id="rule_group_version" value="{fmt["rule_group_version"]}"/>\n'
            f'\t<boolean id="beta" value="false"/>\n\t<string id="orvs" value="{fmt["db_version"]}"/>\n'
            f'\t<string id="svvs" value="{fmt["db_version"]}"/>\n</record>\n')
    return (head + "\n".join(w.out) + tail).replace("\n", "\r\n")


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    errs = validate(cfg)
    if errs:
        print("VALIDATION FAILED:\n  " + "\n  ".join(errs))
        sys.exit(2)
    Path(sys.argv[2]).write_bytes(build(cfg, check=False).encode("ascii"))
    print("written", sys.argv[2])
