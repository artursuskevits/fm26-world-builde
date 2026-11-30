"""Generate an FM26 Pre-Game Editor db_changes XML from a JSON config.

Format VERIFIED by differential export (see RESEARCH_LOG.md). Property ids are 4CC codes.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE.parent.parent / "schemas" / "club_properties.json").read_text("utf-8"))
HI = (1 << 32) + 1  # object ref = id * (2^32+1) for base entities (VERIFIED for Nation, City)


def fourcc(s):
    return int.from_bytes(s.encode("ascii"), "big")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Writer:
    def __init__(self, version, seed):
        self.v, self.rng, self.out = version, random.Random(seed), []

    def rid(self):
        return self.rng.randrange(1, 2**31)

    def record(self, tbl, uid, prop, value_xml, odvl_xml, flags):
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

    def create(self, tbl, full_uid):
        v = ('\t\t\t<record id="new_value">\n'
             f'\t\t\t\t<integer id="database_table_type" value="{tbl}"/>\n'
             '\t\t\t\t<integer id="dcty" value="0"/>\n'
             f'\t\t\t\t<large id="db_unique_id" value="{full_uid}"/>\n\t\t\t</record>')
        self.record(55, 4294967297, fourcc("ADDR"), v, None, ["is_client_field"])


def odvl_int(val):
    return '\t\t\t<null id="odvl"/>' if val is None else f'\t\t\t<integer id="odvl" value="{val}"/>'


def build(cfg):
    fmt, ids, club = cfg["format"], cfg["ids"], dict(cfg["club"])
    club["wage_budget_weekly"] = round(club.pop("wage_budget_monthly") * 12 / 52)
    uid = (ids["club_random_id"] << 32) | ids["club_unique_id"]
    props, tbl = SCHEMA["properties"], SCHEMA["table_type"]
    w = Writer(fmt["version"], seed=uid)
    w.create(tbl, uid)
    for key, p in props.items():
        if key not in club and p["kind"] not in ("nation", "city"):
            continue
        pid = fourcc(p["fourcc"])
        flags = (["is_client_field"] if p.get("client") else []) + (["is_language_field"] if p.get("language") else [])
        kind = p["kind"]
        if kind == "string":
            w.record(tbl, uid, pid, f'\t\t\t<string id="new_value" value="{esc(club[key])}"/>',
                     f'\t\t\t<string id="odvl" value="{esc(p["odvl"])}"/>', flags)
        elif kind in ("nation", "city"):
            ref_key = "Nnat" if kind == "nation" else "city"
            db_id = club["nation_db_id"] if kind == "nation" else club["city_db_id"]
            v = (f'\t\t\t<record id="new_value">\n\t\t\t\t<large id="{ref_key}" value="{db_id * HI}"/>\n'
                 f'\t\t\t\t<integer id="DBID" value="{db_id}"/>\n\t\t\t</record>')
            o = (f'\t\t\t<record id="odvl">\n\t\t\t\t<large id="Nnat" value="{p["odvl_nnat"] * HI}"/>\n\t\t\t</record>'
                 if kind == "nation" else '\t\t\t<null id="odvl"/>')
            w.record(tbl, uid, pid, v, o, flags)
        else:
            if "enable" in p:
                e = p["enable"]
                w.record(tbl, uid, pid, f'\t\t\t<{e["tag"]} id="new_value" value="{e["value"]}"/>',
                         '\t\t\t<null id="odvl"/>', flags)
            w.record(tbl, uid, pid, f'\t\t\t<integer id="new_value" value="{club[key]}"/>', odvl_int(p["odvl"]), flags)
    head = '<record>\n\t<list id="verf"/>\n\t<list id="db_changes">\n'
    tail = ('\n\t</list>\n\t<integer id="EDvb" value="1"/>\n\t<string id="EDfb" value=""/>\n'
            f'\t<integer id="version" value="{fmt["version"]}"/>\n'
            f'\t<integer id="rule_group_version" value="{fmt["rule_group_version"]}"/>\n'
            f'\t<boolean id="beta" value="false"/>\n\t<string id="orvs" value="{fmt["db_version"]}"/>\n'
            f'\t<string id="svvs" value="{fmt["db_version"]}"/>\n</record>\n')
    return (head + "\n".join(w.out) + tail).replace("\n", "\r\n")


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    Path(sys.argv[2]).write_bytes(build(cfg).encode("ascii"))
    print("written", sys.argv[2])
