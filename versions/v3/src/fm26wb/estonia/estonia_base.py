"""estonia_base: a RuleSet of any Estonia base export plus safe-writing helpers shared by the modules.

The baseline is a LOCAL editor export of a third-party base (never committed). Any modification invalidates the
editor's verification marks, so `strip_verification` removes them: the editor must re-run Test Rules.
"""
import hashlib
from pathlib import Path

from ..ruleset import RuleError, RuleSet, kid, val  # noqa: F401  (re-exported)


class BuildError(Exception):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Base(RuleSet):
    def __init__(self, path):
        try:
            super().__init__(path)
            if not self.files:
                raise BuildError("baseline has no Advanced Rules (<list id='files'>)")
            self.nation  # noqa: B018  exactly one nation file
        except RuleError as e:
            raise BuildError(str(e)) from None

    def division_ids(self):
        return self.divisions()

    def strip_verification(self):
        removed = 0
        for parent in self.nation.iter():
            for c in list(parent):
                if c.get("id") == "verf" and parent is not self.root:
                    for s in list(c):
                        c.remove(s)
                        removed += 1
                if c.get("id") == "generated_start_date_rules":
                    parent.remove(c)
                    removed += 1
        return removed

    def write(self, path):
        path = Path(path)
        if path.resolve() == self.path.resolve():
            raise BuildError("refusing to overwrite the baseline")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.tree.write(path, encoding="utf-8", xml_declaration=False)
