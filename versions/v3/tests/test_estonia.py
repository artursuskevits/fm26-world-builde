"""Estonia modules and generic rules tools. Synthetic base; local third-party exports are used only if present."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
import synth  # noqa: E402
from fm26wb import checks, xmlmodel  # noqa: E402
from fm26wb.estonia import build, calendar_check, custom_club, estonia_calendar, estonia_economy, estonia_registration  # noqa: E402
from fm26wb.estonia.estonia_base import Base, BuildError, sha256  # noqa: E402
from fm26wb.ruleset import RuleError, RuleSet, items, kid, val  # noqa: E402

CFG = json.loads((ROOT / "configs" / "estonia.json").read_text(encoding="utf-8"))
CLUB = json.loads((ROOT / "configs" / "club_test.json").read_text(encoding="utf-8"))["custom_club"]
B31 = CFG["calendar_B31"]
SAMPLES = sorted((ROOT / "samples").rglob("*.xml")) + sorted((ROOT / "research").glob("exports_local/*.xml"))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self.dir.name)
        self.path = self.write("base.xml", synth.base())

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name, text):
        p = self.tmp / name
        p.write_text(text, encoding="utf-8")
        return p

    def base(self):
        return Base(self.path)

    def build(self, modules, out="out.xml", **over):
        return build.run({**CFG, "baseline": str(self.path), **over}, self.tmp / out, modules)


class RuleSetTests(Fixture):
    def test_selectors_do_not_depend_on_ids(self):
        other = RuleSet(self.write("o.xml", synth.base(top=9001, low=9002, cup=9003)))
        self.assertEqual(other.select("top"), ["9001"])
        self.assertEqual(other.select("lowest"), ["9002"])
        self.assertEqual(other.select("cups"), ["9003"])
        self.assertEqual(other.select("type:main_cup"), ["9003"])
        self.assertEqual(other.select("level:7"), [])
        with self.assertRaises(RuleError):
            other.one("level:7")

    def test_damaged_incomplete_and_missing_inputs(self):
        for name, text in (("cut.xml", synth.base()[:500]), ("empty.xml", ""), ("other.xml", "<html></html>"),
                           ("norules.xml", "<record><list id='db_changes'/></record>")):
            with self.assertRaises(BuildError, msg=name):
                Base(self.write(name, text))
        with self.assertRaises(BuildError):
            Base(self.tmp / "absent.xml")

    def test_missing_optional_fields(self):
        text = synth.base().replace('<list id="transfer_windows">', '<list id="other">').replace('<list id="reserve_leagues">', '<list id="other2">')
        rs = Base(self.write("m.xml", text))
        estonia_calendar.apply(rs, B31)
        self.assertEqual(checks.reserves(rs), [])


class CheckTests(Fixture):
    def test_clean_base(self):
        self.assertEqual([f for f in checks.audit(self.base()) if f["severity"] == "error"], [])

    def test_promotion_relegation_mismatch_and_team_count(self):
        bad = synth.base().replace('<integer id="number_places" value="2"/><large id="competition" value="100"/>',
                                   '<integer id="number_places" value="1"/><large id="competition" value="100"/>')
        bad = bad.replace('<integer id="number_teams" value="12"/>', '<integer id="number_teams" value="13"/>')
        codes = {f["code"] for f in checks.audit(RuleSet(self.write("bad.xml", bad)))}
        self.assertLessEqual({"flow", "team-count"}, codes)

    def test_dangling_reference(self):
        bad = synth.base().replace('<integer id="number_places" value="2"/><large id="competition" value="200"/>',
                                   '<integer id="number_places" value="2"/><large id="competition" value="999"/>')
        self.assertIn("dangling-ref", {f["code"] for f in checks.integrity(RuleSet(self.write("d.xml", bad)))})

    def test_conflicts(self):
        def export(value):
            return ('<record><list id="db_changes"><record><integer id="database_table_type" value="3"/><large id="db_unique_id" value="5"/>'
                    f'<unsigned id="property" value="1131570281"/><integer id="new_value" value="{value}"/></record></list></record>')
        a, b = RuleSet(self.write("a.xml", export(1))), RuleSet(self.write("b.xml", export(2)))
        self.assertEqual([f["code"] for f in checks.conflicts(a, b)], ["field-conflict"])
        self.assertEqual([f["code"] for f in checks.conflicts(a, a)], ["same-change"])
        self.assertIn("rules-conflict", {f["code"] for f in checks.conflicts(self.base(), self.base())})


class RegistrationTests(Fixture):
    def test_variant_by_selector_and_unsupported_reported(self):
        rep = estonia_registration.apply(self.base(), CFG["registration_variants"]["D"])
        self.assertEqual(rep["changed_entries"], 3)
        self.assertTrue(any(u.startswith("youth_exempt_under") for u in rep["unsupported"]))
        self.assertIn("level:6", rep["selectors_without_match"])

    def test_loan_rules_use_target_competition(self):
        b = self.base()
        estonia_registration.apply(b, {"rules": {"top": {"loans": {"from_one_club_same_division": 1, "in_season": 5}}}})
        rules = items(items(b.nation, "fixture_rules")[0], "squad_selection_rules")
        self.assertEqual(val(kid(rules[0], "competition"), "competition"), "100")
        self.assertEqual(val(rules[1], "subtype"), "max_players_on_loan_in_season")

    def test_unknown_setting_refused(self):
        with self.assertRaises(BuildError):
            estonia_registration.apply(self.base(), {"rules": {"top": {"made_up": 1}}})


class CalendarTests(Fixture):
    def test_split_season_break_and_youth(self):
        b = self.base()
        estonia_calendar.apply(b, B31)
        self.assertTrue(b.is_split_season())
        rec = items(b.nation, "invalid_fixture_date_range")[0]
        self.assertEqual((val(kid(rec, "start_date"), "month"), val(kid(rec, "end_date"), "year")), ("dec", "2001"))
        self.assertEqual(val(kid(items(b.nation, "reserve_leagues")[0], "end_date"), "month"), "jun")

    def test_twenty_seasons_static(self):
        b = self.base()
        estonia_calendar.apply(b, B31)
        rep = calendar_check.simulate(b, B31)
        self.assertEqual(len(rep["seasons"]), 20)
        self.assertTrue(rep["seasons"][0]["leap"])
        self.assertEqual([s["errors"] for s in rep["seasons"] if s["errors"]], [])
        self.assertIn("not a game test", rep["note"])

    def test_checker_catches_problems(self):
        b = self.base()  # spring-autumn base checked against the autumn-spring window
        codes = {i["code"] for i in calendar_check.check_season(b, B31, 2027)[0]}
        self.assertIn("youth-calendar", codes)
        tight = copy.deepcopy(B31)
        tight["winter_break"] = ["1 sep", "1 may"]
        estonia_calendar.apply(b, B31)
        self.assertIn("not-enough-dates", {i["code"] for i in calendar_check.check_season(b, tight, 2027)[0]})

    def test_official_windows_and_leap_day(self):
        self.assertEqual(calendar_check.windows(2028)[1][0].isoformat(), "2028-05-29")
        import xml.etree.ElementTree as ET
        rec = ET.fromstring(synth.date("d", 29, "feb", "none", 2001))
        self.assertEqual(calendar_check.template_date(rec, 2027).isoformat(), "2028-02-29")
        self.assertEqual(calendar_check.template_date(rec, 2028).isoformat(), "2029-02-28")


class EconomyTests(Fixture):
    def entry(self, **kw):
        e = copy.deepcopy(CFG["economy"]["payments"][5])
        e.update(kw)
        return {"eur_per_gbp": 1.157, "payments": [e]}

    def test_nothing_approved_by_default(self):
        self.assertIn("skipped", self.build(["economy"])["economy"])
        self.assertFalse([e for e in CFG["economy"]["payments"] if e["apply"]])
        self.assertEqual(estonia_economy.validate_table(CFG["economy"]["payments"]), [])

    def test_approved_entry_written_in_gbp(self):
        b = self.base()
        estonia_economy.apply(b, self.entry(apply=True))
        self.assertEqual(val(items(b.comps["100"], "initial_tv_money")[0], "cash"), "190147")

    def test_unsourced_or_uefa_refused(self):
        for bad in (self.entry(apply=True, confidence="none"), self.entry(apply=True, selector="uefa")):
            with self.assertRaises(BuildError):
                estonia_economy.apply(self.base(), bad)


class ClubTests(Fixture):
    def club(self, **membership):
        c = copy.deepcopy(CLUB)
        c["membership"] = membership
        return c

    def test_undecided_stops(self):
        with self.assertRaisesRegex(BuildError, "needs your decisions"):
            custom_club.apply(self.base(), CFG["custom_club"])

    def test_slot_adds_only_club_and_stadium(self):
        b = self.base()
        rep = custom_club.apply(b, self.club(mode="slot", selector="lowest"))
        self.assertEqual((rep["players_created"], rep["staff_created"]), (0, 0))
        self.build(["club"], custom_club=self.club(mode="slot", selector="lowest"))
        tables = {r.table for r in RuleSet(self.tmp / "out.xml").db}
        self.assertEqual(tables, {"55", "3", "21", "25"})
        self.assertEqual(len(RuleSet(self.tmp / "out.xml").team_list("200")[0]), 1)

    def test_expand_changes_size(self):
        b = self.base()
        rep = custom_club.apply(b, self.club(mode="expand", selector="top"))
        self.assertEqual(rep["expansion"]["to"], 11)
        self.assertEqual(b.required("100"), (11, 11))
        self.assertEqual(b.format("100")["teams"], 11)

    def test_replace_keeps_old_team_in_database(self):
        rep = custom_club.apply(self.base(), self.club(mode="replace", selector="top", old_team_id=123))
        self.assertEqual(rep["mode"], "replace")

    def test_applied_twice_is_detected(self):
        self.build(["club"], custom_club=self.club(mode="none"))
        with self.assertRaisesRegex(BuildError, "ID CONFLICT"):
            custom_club.apply(Base(self.tmp / "out.xml"), self.club(mode="none"))

    def test_unsupported_field_refused(self):
        c = self.club(mode="none")
        c["colours"] = ["blue"]
        with self.assertRaisesRegex(BuildError, "not supported"):
            custom_club.apply(self.base(), c)


class BuildTests(Fixture):
    def test_modules_independent_and_combined(self):
        club = copy.deepcopy(CLUB)
        sets = [[], ["registration:A"], ["registration:B"], ["registration:C"], ["registration:D"], ["calendar"],
                ["calendar:B31"], ["economy"], ["club"], ["registration:D", "calendar:B31", "economy", "club"]]
        for mods in sets:
            rep = self.build(mods, custom_club=club)
            self.assertEqual(rep["new_problems"], [], mods)
            self.assertEqual(rep["editor_test_rules"], "NOT RUN")

    def test_reproducible_and_order_independent(self):
        a = self.build(["registration:D", "calendar:B31", "club"], "a.xml", custom_club=CLUB)
        b = self.build(["club", "calendar:B31", "registration:D"], "b.xml", custom_club=CLUB)
        self.assertEqual(a["output_sha256"], b["output_sha256"])

    def test_original_never_modified(self):
        before = sha256(self.path)
        self.build(["registration:D", "calendar:B31"])
        self.assertEqual(sha256(self.path), before)
        with self.assertRaises(BuildError):
            self.build(["registration:A"], "base.xml")

    def test_repeated_application_refused(self):
        self.build(["calendar:B31"], "once.xml")
        with self.assertRaisesRegex(BuildError, "twice"):
            build.run({**CFG, "baseline": str(self.tmp / "once.xml")}, self.tmp / "twice.xml", ["calendar:B31"])
        with self.assertRaises(BuildError):
            self.build(["calendar", "calendar:B31"])

    def test_verification_dropped_only_when_changed(self):
        self.build([], "b0.xml")
        self.assertIn("26.2.0", (self.tmp / "b0.xml").read_text("utf-8"))
        self.build(["calendar:B31"], "c.xml")
        self.assertNotIn("26.2.0", (self.tmp / "c.xml").read_text("utf-8"))


class ProjectTests(unittest.TestCase):
    def test_no_machine_specific_paths(self):
        files = [p for d in ("src", "configs", "schemas", "scripts") for p in (ROOT / d).rglob("*")
                 if p.suffix in (".py", ".json", ".ps1")]
        bad = [str(p.relative_to(ROOT)) for p in files
               if any(m in p.read_text("utf-8", errors="replace") for m in ("C:\\Users\\", "C:/Users/", "Claude-Data"))]
        self.assertEqual(bad, [])

    def test_xml_round_trip_on_local_samples(self):
        if not SAMPLES:
            self.skipTest("no samples")
        with tempfile.TemporaryDirectory() as d:
            for p in SAMPLES:
                a = RuleSet(p)
                a.tree.write(Path(d) / "x.xml", encoding="utf-8")
                b = RuleSet(Path(d) / "x.xml")
                self.assertEqual(a.dump_lines(), b.dump_lines(), p.name)
                self.assertEqual([r.signature() for r in a.db], [r.signature() for r in b.db], p.name)
                xmlmodel.parse(str(Path(d) / "x.xml"))

    def test_real_estonia_export_if_present(self):
        path = ROOT / CFG["baseline"]
        if not path.exists():
            self.skipTest("local Estonia export not present")
        before = sha256(path)
        with tempfile.TemporaryDirectory() as d:
            for mods in ([], ["registration:A"], ["registration:D"], ["calendar"], ["calendar:B31"]):
                rep = build.run(CFG, Path(d) / "x.xml", mods)
                self.assertEqual(rep["new_problems"], [], mods)
            self.assertEqual([s["errors"] for s in calendar_check.simulate(Base(Path(d) / "x.xml"), B31)["seasons"] if s["errors"]], [])
        self.assertEqual(sha256(path), before)


if __name__ == "__main__":
    unittest.main()
