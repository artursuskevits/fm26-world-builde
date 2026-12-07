"""estonia_economy: a documented payment table; only entries explicitly approved are written.

Entry: {"key", "amount", "currency": "EUR"|"GBP", "year", "source", "confidence": "official"|"press"|"estimate"|"none",
        "xml_field": "initial_tv_money"|"winner_prize_money"|"loser_prize_money"|"appearance_money"|null,
        "selector", "round": int (cup round, 0-based), "builtin_risk", "apply": false}
Money is stored in GBP. Entries with xml_field=null cannot be expressed in rules and are documentation only.
UEFA competition payments belong to the game's own competitions and are never written.
"""
from ..ruleset import items, kid
from .estonia_base import BuildError

ROUND_FIELDS = ("winner_prize_money", "loser_prize_money", "appearance_money")
REQUIRED = ("key", "amount", "currency", "year", "source", "confidence", "xml_field", "builtin_risk", "apply")


def validate_table(entries):
    problems = []
    for e in entries:
        missing = [k for k in REQUIRED if k not in e]
        if missing:
            problems.append(f"{e.get('key')}: missing {missing}")
            continue
        if e["apply"] and (e["confidence"] == "none" or not e["source"]):
            problems.append(f"{e['key']}: cannot apply an unsourced amount")
        if e["apply"] and e["xml_field"] is None:
            problems.append(f"{e['key']}: has no XML field, cannot be applied")
        if e["apply"] and str(e.get("selector", "")).startswith("uefa"):
            problems.append(f"{e['key']}: UEFA payments are handled by the game and must not be written")
        if e["currency"] not in ("EUR", "GBP"):
            problems.append(f"{e['key']}: unsupported currency {e['currency']}")
    return problems


def apply(base, cfg):
    problems = validate_table(cfg["payments"])
    if problems:
        raise BuildError("; ".join(problems))
    chosen = [e for e in cfg["payments"] if e["apply"]]
    if not chosen:
        return {"skipped": "no payment entry is approved"}
    written = []
    for e in chosen:
        amount = int(round(e["amount"] / (cfg["eur_per_gbp"] if e["currency"] == "EUR" else 1)))
        for cid in base.select(e["selector"]):
            f = base.comps[cid]
            if e["xml_field"] == "initial_tv_money":
                tv = items(f, "initial_tv_money")
                if not tv:
                    raise BuildError(f"{cid} has no initial_tv_money entry to change")
                kid(tv[0], "cash").set("value", str(amount))
            elif e["xml_field"] in ROUND_FIELDS:
                rounds = [r for s in items(f, "stages") for r in items(s, "rounds") if kid(r, e["xml_field"]) is not None]
                if not 0 <= e["round"] < len(rounds):
                    raise BuildError(f"{cid}: round {e['round']} does not exist")
                kid(rounds[e["round"]], e["xml_field"]).set("value", str(amount))
            else:
                raise BuildError(f"unsupported XML field {e['xml_field']}")
            written.append(f"{e['key']} -> {cid}.{e['xml_field']} = {amount} GBP")
    return {"written": written}
