"""Generic model of an FM26 Pre-Game Editor export (`db_changes` XML).

An export is a header plus an append-only *log* of change records. This module parses the log into
normalised records (service fields dropped), builds the effective state (last write wins; list operations
kept as sequences) and serialises records back to XML. Format VERIFIED by differential exports (RESEARCH_LOG E02-E10).
"""
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

ADDR = 1094992978          # 'ADDR' = "create object" marker, table 55
SERVICE_FIELDS = {"version", "db_random_id"}          # never semantically relevant
INTERNAL_NESTED_ID = "id"                              # editor adds this inside nested records on re-export
FLAG_TAGS = ("is_client_field", "is_language_field")


def fourcc(n):
    b = int(n).to_bytes(4, "big")
    return b.decode("ascii") if all(32 <= c < 127 for c in b) else str(n)


# ----- Val: (tag, attrs_tuple, children_tuple) ; children = ((id, Val), ...) -----
def to_val(el):
    attrs = tuple(sorted((k, v) for k, v in el.attrib.items() if k != "id"))
    kids = tuple((c.get("id"), to_val(c)) for c in el if not (el.tag == "record" and c.get("id") == INTERNAL_NESTED_ID))
    return (el.tag, attrs, kids)


def val_to_json(v):
    tag, attrs, kids = v
    return {"tag": tag, "attrs": dict(attrs), "children": [[i, val_to_json(c)] for i, c in kids]}


def val_from_json(j):
    return (j["tag"], tuple(sorted(j["attrs"].items())), tuple((i, val_from_json(c)) for i, c in j["children"]))


def val_short(v):
    tag, attrs, kids = v
    if tag == "null":
        return "null"
    if tag == "record":
        return "{" + ", ".join(f"{i}={val_short(c)}" for i, c in kids) + "}"
    a = dict(attrs)
    return a.get("value", str(a))


def val_xml(v, id_, indent):
    tag, attrs, kids = v
    pad = "\t" * indent
    at = "".join(f' {k}="{escape(x)}"' for k, x in attrs)
    ident = f' id="{id_}"' if id_ is not None else ""
    if not kids:
        return f"{pad}<{tag}{ident}{at}/>"
    inner = "\n".join(val_xml(c, i, indent + 1) for i, c in kids)
    return f"{pad}<{tag}{ident}{at}>\n{inner}\n{pad}</{tag}>"


def escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


@dataclass
class Rec:
    index: int
    table: int
    uid: int                  # full 64-bit db_unique_id
    prop: int
    new: tuple
    odvl: tuple = None        # None = field absent
    flags: tuple = ()
    extra: tuple = ()         # other unknown child ids (kept for fidelity)

    @property
    def low(self):
        return self.uid & 0xFFFFFFFF

    def signature(self):
        """Identity of a change independent of random ids / versions / order."""
        return (self.table, self.uid, self.prop, self.new, self.odvl, self.flags)

    def is_create(self):
        return self.table == 55 and self.prop == ADDR

    def is_enable_marker(self):
        return self.new[0] == "real" and self.odvl is not None and self.odvl[0] == "null"

    def list_op(self):
        if self.new[0] == "record":
            d = dict(self.new[2])
            if "lsop" in d:
                return dict(d["lsop"][1]).get("value")
        return None


@dataclass
class Export:
    path: str
    header: dict
    records: list
    text: str = ""
    newline: str = "\r\n"


def parse(path):
    text = Path(path).read_bytes().decode("utf-8")
    return parse_text(text, str(path))


def parse_text(text, path="<memory>"):
    root = ET.fromstring(text)
    header = {}
    for c in root:
        if c.tag != "list" or c.get("id") != "db_changes":
            header[c.get("id")] = c.get("value") if c.get("value") is not None else ("list" if c.tag == "list" else None)
    recs = []
    lst = root.find("list[@id='db_changes']")
    for i, r in enumerate(lst if lst is not None else []):
        d = {c.get("id"): c for c in r}
        extra = tuple(sorted(k for k in d if k not in ("database_table_type", "db_unique_id", "property", "new_value", "odvl") + tuple(SERVICE_FIELDS) + FLAG_TAGS))
        recs.append(Rec(
            index=i,
            table=int(d["database_table_type"].get("value")),
            uid=int(d["db_unique_id"].get("value")),
            prop=int(d["property"].get("value")),
            new=to_val(d["new_value"]) if "new_value" in d else ("absent", (), ()),   # e.g. delete-style records have no new_value
            odvl=to_val(d["odvl"]) if "odvl" in d else None,
            flags=tuple(f for f in FLAG_TAGS if f in d),
            extra=extra,
        ))
    nl = "\r\n" if "\r\n" in text else "\n"
    return Export(path, header, recs, text, nl)


# ----- effective state -----
@dataclass
class State:
    created: dict = field(default_factory=dict)      # (table, full_uid) -> create record index
    props: dict = field(default_factory=dict)        # (table, uid, prop) -> Val  (last write wins)
    list_ops: dict = field(default_factory=dict)     # (table, uid, prop) -> [Val,...] in order


def effective_state(exp):
    st = State()
    for r in exp.records:
        if r.is_create():
            d = dict(r.new[2])
            t = int(dict(d["database_table_type"][1])["value"])
            u = int(dict(d["db_unique_id"][1])["value"])
            st.created[(t, u)] = r.index
            continue
        if r.is_enable_marker():
            continue
        k = (r.table, r.uid, r.prop)
        if r.list_op() is not None:
            st.list_ops.setdefault(k, []).append(r.new)
        else:
            st.props[k] = r.new
    return st


def describe(key):
    t, u, p = key
    return f"table {t} obj {u & 0xFFFFFFFF} prop {fourcc(p)}({p})"
