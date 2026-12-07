"""Automated tests for the World Builder v1 generator.  Run: py -3.14 -I -m unittest discover -s tests -v  (from project root, with src on path)."""
import copy
import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fm26wb import world  # noqa: E402

CFG = json.loads((ROOT / "configs" / "globe_fc_v1.json").read_text("utf-8"))


def effective(xml_text):
    out = {}
    for rec in ET.fromstring(xml_text).find("list[@id='db_changes']"):
        d = {c.get("id"): c for c in rec}
        nv = d["new_value"]
        if nv.tag == "real":
            continue
        val = tuple((c.get("id"), c.get("value")) for c in nv if c.get("id") != "id") if nv.tag == "record" else nv.get("value")
        out[(d["database_table_type"].get("value"), d["db_unique_id"].get("value"), d["property"].get("value"))] = val
    return out


class ValidationTests(unittest.TestCase):
    def test_reference_config_is_valid(self):
        self.assertEqual(world.validate(CFG), [])

    def test_duplicate_id_detected(self):
        c = copy.deepcopy(CFG)
        c["objects"].append(copy.deepcopy(c["objects"][1]))
        c["objects"][-1]["key"] = "clone"
        errs = world.validate(c)
        self.assertTrue(any("ID CONFLICT" in e for e in errs), errs)

    def test_conflict_with_base_db_detected(self):
        known = copy.deepcopy(world.KNOWN)
        known["occupied"]["club"] = [2000778245]
        self.assertTrue(any("already exists in base DB" in e for e in world.validate(CFG, known=known)))

    def test_dangling_stadium_reference(self):
        c = copy.deepcopy(CFG)
        c["objects"][1]["props"]["stadium"] = "@nope"
        self.assertTrue(any("DANGLING REF" in e for e in world.validate(c)))

    def test_wrong_target_table(self):
        c = copy.deepcopy(CFG)
        c["objects"][1]["props"]["stadium"] = "@globe_fc"
        self.assertTrue(any("WRONG TARGET" in e for e in world.validate(c)))

    def test_unknown_base_ids(self):
        c = copy.deepcopy(CFG)
        c["objects"][1]["props"]["city"] = {"db_id": 999}
        c["competition_changes"][0]["competition_id"] = 1
        errs = world.validate(c)
        self.assertEqual(sum("UNKNOWN BASE ID" in e for e in errs), 2, errs)

    def test_range_checks(self):
        c = copy.deepcopy(CFG)
        c["objects"][1]["props"]["youth_facilities"] = 25
        self.assertTrue(any("outside 0..20" in e for e in world.validate(c)))

    def test_build_refuses_invalid(self):
        c = copy.deepcopy(CFG)
        c["objects"][1]["props"]["stadium"] = "@nope"
        with self.assertRaises(world.ConfigError):
            world.build(c)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.xml = world.build(CFG)
        self.eff = effective(self.xml)

    def test_xml_wellformed_and_ascii_crlf(self):
        ET.fromstring(self.xml)
        self.xml.encode("ascii")
        self.assertIn("\r\n", self.xml)

    def test_object_refs_use_full_uid(self):
        club = CFG["objects"][1]
        arena = CFG["objects"][0]
        stad_ref = self.eff[("3", str(world.full_uid(club)), str(world.fourcc("Csti")))]
        self.assertEqual(dict(stad_ref)["stad"], str(world.full_uid(arena)))
        self.assertEqual(dict(stad_ref)["DBID"], "2000517723")

    def test_currency_conversion(self):
        club = CFG["objects"][1]
        uid = str(world.full_uid(club))
        bal = int(self.eff[("3", uid, str(world.fourcc("Ccba")))])
        wage = int(self.eff[("3", uid, str(world.fourcc("Crmb")))])
        self.assertEqual(bal, round(100000 / 1.157))
        self.assertEqual(wage, round(8000 * 12 / 52 / 1.157))

    def test_competition_swap_record(self):
        key = ("25", str(33000117 * world.HI), str(world.fourcc("ctms")))
        v = self.eff[key]
        self.assertEqual(dict(v)["lsop"], "0")

    def test_matches_verified_editor_sample_structure(self):
        """Stadium/club/competition effective values must equal what the editor itself exported (samples/s05_swap.xml)."""
        sample = effective((ROOT / "samples" / "s05_swap.xml").read_text("ascii"))
        for k in self.eff:
            if k[0] in ("21",) or (k[0] == "3" and k[2] in (str(world.fourcc(x)) for x in ("Csti", "Cnam"))):
                self.assertIn(k, sample, f"generated property {k} never seen in editor export")
        stad = [k for k in self.eff if k[0] == "21"]
        for k in stad:
            if k[2] == str(world.fourcc("Snam")):
                self.assertEqual(self.eff[k], sample[k])

    def test_deterministic(self):
        self.assertEqual(self.xml, world.build(CFG))


if __name__ == "__main__":
    unittest.main()
