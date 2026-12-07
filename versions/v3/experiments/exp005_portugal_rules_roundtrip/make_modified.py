"""exp005: programmatically change exactly one rule value in an editor export (Portugal nation rules, season_update_day.day_of_month 30 -> 29).
Usage: py -3.14 -I make_modified.py a1_remove_friendly.xml a4_modified.xml"""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
pat = r'(<record id="season_update_day">.*?<integer id="day_of_month" value=")30("/>)'
new, n = re.subn(pat, r"\g<1>29\g<2>", t, count=1, flags=re.S)
assert n == 1, "pattern not found exactly once"
open(dst, "wb").write(new.encode("utf-8"))
print("changed 1 value; bytes", len(t), "->", len(new))
