"""Creates dist/fm26wb-v3.zip (shareable: only git-publishable files + our own XML) and
dist/private-exports.zip (local editor exports of third-party mods: for YOUR OWN computers only, never publish).
Usage: py -3 -I scripts/make_package.py
"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from fm26wb import world  # noqa: E402

DIST = ROOT / "dist"


def pack(path, entries, manifest_name="MANIFEST.sha256"):
    manifest = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(entries.items()))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(entries.items()):
            z.writestr(name, data)
        z.writestr(manifest_name, manifest)
    print(f"{path.relative_to(ROOT)}: {len(entries)} files, sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


def main():
    DIST.mkdir(exist_ok=True)
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True)
    names = [n for n in listed.stdout.decode("utf-8").split("\0") if n and not n.startswith(("versions/", "dist/")) and not n.endswith(".fmf")]
    names.append("versions/v0/globe_fc_v0.xml")  # our own XML, needed by a test
    entries = {n: (ROOT / n).read_bytes() for n in names if (ROOT / n).is_file()}
    club = json.loads((ROOT / "configs" / "club_test.json").read_text("utf-8"))["custom_club"]
    known = {**world.KNOWN, "nation": {**world.KNOWN["nation"], "766": "Estonia"}}
    club["objects"][1]["props"]["nation"] = {"db_id": 766}
    own = world.build({"format": club["format"], "currency": club["currency"], "objects": club["objects"]}, known=known)
    entries["generated/zz_test_club_only.xml"] = own.encode("ascii")
    pack(DIST / "fm26wb-v3.zip", entries)
    private = [p for pattern in ("research/exports_local/*.xml", "research/tower_export/*.xml", "samples/phase3/*.xml")
               for p in ROOT.glob(pattern)]
    if private:
        pack(DIST / "private-exports.zip", {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in private}, "MANIFEST.private.sha256")


if __name__ == "__main__":
    main()
