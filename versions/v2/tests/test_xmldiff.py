"""Tests of the diff/patch toolkit on REAL editor exports in samples/ (no synthetic format assumptions)."""
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fm26wb import catalog, xmldiff as D, xmlmodel as X  # noqa: E402

S = ROOT / "samples"


def load(name):
    return X.parse(S / name)


class ParseTests(unittest.TestCase):
    def test_all_editor_exports_parse(self):
        for p in sorted(S.glob("*.xml")):
            e = X.parse(p)
            self.assertGreater(len(e.records), 0, p.name)
            self.assertIn("version", e.header)

    def test_fourcc_decoding(self):
        self.assertEqual(X.fourcc(1131307373), "Cnam")
        self.assertEqual(X.fourcc(1668574579), "ctms")

    def test_enable_markers_ignored_in_state(self):
        st = X.effective_state(load("s03_fin_infra.xml"))
        ctbu = [k for k in st.props if k[2] == 1131700853]
        self.assertEqual(len(ctbu), 1)
        self.assertEqual(X.val_short(st.props[ctbu[0]]), "0")


class NormalisationTests(unittest.TestCase):
    def test_random_ids_and_versions_ignored(self):
        text = (S / "s03_fin_infra.xml").read_text("ascii")
        rng = random.Random(5)
        mutated = re.sub(r'(id="db_random_id" value=")\d+', lambda m: m.group(1) + str(rng.randrange(1, 10**9)), text)
        d = D.semantic_diff(X.parse_text(text), X.parse_text(mutated))
        self.assertEqual(sum(d["summary"].values()), 0)

    def test_nested_internal_id_ignored(self):
        # editor re-export adds <integer id="id"> inside nested records (E06)
        d = D.semantic_diff(X.parse(ROOT / "output" / "globe_fc_v1.xml"), load("r02_roundtrip.xml"))
        self.assertEqual(sum(d["summary"].values()), 0, D.diff_text(d))

    def test_v0_generated_equals_editor_roundtrip(self):
        d = D.semantic_diff(X.parse(ROOT / "versions" / "v0" / "globe_fc_v0.xml"), load("r01_roundtrip.xml"))
        self.assertEqual(sum(d["summary"].values()), 0, D.diff_text(d))

    def test_record_order_independent(self):
        text = (S / "s03_fin_infra.xml").read_text("ascii")
        blocks = re.findall(r"\t\t<record>.*?\n\t\t</record>", text, re.S)
        head, tail = text.split(blocks[0], 1)[0], text.rsplit(blocks[-1], 1)[1]
        mid = blocks[1:-1]
        # swap two records touching different properties (names)
        mid[0], mid[1] = mid[1], mid[0]
        reordered = head + blocks[0] + "\n" + "\n".join(mid) + "\n" + blocks[-1] + tail
        d = D.semantic_diff(X.parse_text(text), X.parse_text(reordered))
        self.assertEqual(sum(d["summary"].values()), 0, D.diff_text(d))


class SemanticDiffTests(unittest.TestCase):
    def test_names_experiment(self):
        d = D.semantic_diff(load("s00_blank_club.xml"), load("s01_names.xml"))
        self.assertEqual(len(d["props_added"]), 4)
        self.assertEqual(len(d["objects_added"]), 0)
        self.assertIn("Cnam", " ".join(e["what"] for e in d["props_added"]))

    def test_value_change_detected(self):
        text = (S / "s01_names.xml").read_text("ascii")
        changed = text.replace('value="GLOBEX"', 'value="GLOBEY"')
        d = D.semantic_diff(X.parse_text(text), X.parse_text(changed))
        self.assertEqual(len(d["props_changed"]), 1)
        self.assertEqual((d["props_changed"][0]["old"], d["props_changed"][0]["new"]), ("GLOBEX", "GLOBEY"))

    def test_removed_and_object_added(self):
        d = D.semantic_diff(load("s03_fin_infra.xml"), load("s04_stadium.xml"))
        self.assertEqual({o["table"] for o in d["objects_added"]}, {21})
        self.assertTrue(any("Csti" in e["what"] for e in d["props_added"]))
        d2 = D.semantic_diff(load("s04_stadium.xml"), load("s00_blank_club.xml"))
        self.assertGreater(len(d2["props_removed"]), 20)
        self.assertEqual({o["table"] for o in d2["objects_removed"]}, {21})

    def test_list_op_detected(self):
        d = D.semantic_diff(load("s04_stadium.xml"), load("s05_swap.xml"))
        self.assertEqual(len(d["list_ops_added"]), 1)
        self.assertIn("ctms", d["list_ops_added"][0]["what"])
        self.assertEqual(sum(len(d[k]) for k in ("props_added", "props_removed", "props_changed", "objects_added")), 0)


class PatchTests(unittest.TestCase):
    PAIRS = [("s00_blank_club.xml", "s01_names.xml"), ("s01_names.xml", "s02_details.xml"),
             ("s02_details.xml", "s03_fin_infra.xml"), ("s04_stadium.xml", "s05_swap.xml")]

    def test_patch_reproduces_modified(self):
        for a, b in self.PAIRS:
            ea, eb = load(a), load(b)
            gen = X.parse_text(D.apply_patch(ea, D.make_patch(ea, eb)))
            self.assertTrue(catalog.same_state(gen, eb), (a, b))

    def test_patch_applies_to_other_file(self):
        """The swap patch (found in s04->s05) applied to the *generated v1 without the swap* yields the swap again."""
        patch = D.make_patch(load("s04_stadium.xml"), load("s05_swap.xml"))
        target = load("s04_stadium.xml")
        out = X.parse_text(D.apply_patch(target, patch))
        self.assertEqual(len(X.effective_state(out).list_ops), 1)
        # and onto an export that already contains it -> still parses, list-op duplicated (documented behaviour)
        twice = X.parse_text(D.apply_patch(out, patch))
        self.assertEqual(len(next(iter(X.effective_state(twice).list_ops.values()))), 2)

    def test_apply_keeps_header_and_newlines_and_target_file(self):
        t = S / "s01_names.xml"
        before = t.read_bytes()
        e = X.parse(t)
        txt = D.apply_patch(e, D.make_patch(load("s00_blank_club.xml"), load("s03_fin_infra.xml")))
        self.assertEqual(t.read_bytes(), before)
        self.assertNotIn("\n", txt.replace("\r\n", ""))
        out = X.parse_text(txt)
        self.assertEqual(out.header["rule_group_version"], e.header["rule_group_version"])

    def test_empty_db_changes_target(self):
        empty = X.parse_text('<record>\r\n\t<list id="verf"/>\r\n\t<list id="db_changes"/>\r\n\t<integer id="version" value="3733"/>\r\n</record>\r\n')
        e = load("s01_names.xml")
        out = X.parse_text(D.apply_patch(empty, D.make_patch(load("s00_blank_club.xml"), e)))
        self.assertEqual(len(out.records), 5)


class CatalogTests(unittest.TestCase):
    def test_catalog_entries_verify(self):
        res = catalog.verify()
        self.assertGreaterEqual(len(res), 4)
        for name, stored_ok, regen_ok in res:
            self.assertTrue(stored_ok and regen_ok, name)


class FmfStructureTests(unittest.TestCase):
    """Structural facts only (no decoding). Skipped if the research copies are absent."""

    def test_header_layout_of_all_copies(self):
        from fm26wb import fmf_header
        files = sorted((ROOT / "research" / "mods_copy").glob("*.fmf"))
        if not files:
            self.skipTest("no research copies")
        for f in files:
            i = fmf_header.info(f)
            self.assertEqual(i["magic"], "afe.")
            self.assertEqual(i["zstd_magic_positions"][0], i["len24_at9"] + 18, f.name)
            self.assertTrue(170 <= i["size_minus_len24"] <= 230, f.name)

    def test_two_comps_only_candidates_have_flag_zero(self):
        from fm26wb import fmf_header
        flags = {f.name: fmf_header.info(f)["byte24_27"] for f in (ROOT / "research" / "mods_copy").glob("*.fmf")}
        if not flags:
            self.skipTest("no research copies")
        zero = sorted(n for n, v in flags.items() if v.startswith("0000"))
        self.assertEqual(zero, ["Remove international friendly v4.0.fmf", "UEFA Super League.fmf"])


if __name__ == "__main__":
    unittest.main()
