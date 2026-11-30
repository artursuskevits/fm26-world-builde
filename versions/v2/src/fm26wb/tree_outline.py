"""Print an outline of an editor XML export: root children, and for chosen nodes the id-path structure with counts."""
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def outline(el, depth, max_depth, out, path=""):
    kids = list(el)
    c = Counter((k.tag, k.get("id")) for k in kids)
    for (tag, id_), n in c.items():
        sample = next(k for k in kids if (k.tag, k.get("id")) == (tag, id_))
        val = sample.get("value")
        out.append(f"{'  ' * depth}{tag} id={id_}" + (f" x{n}" if n > 1 else "") + (f" e.g. value={val}" if val is not None and len(list(sample)) == 0 else ""))
        if depth < max_depth and len(list(sample)):
            outline(sample, depth + 1, max_depth, out)


if __name__ == "__main__":
    root = ET.parse(sys.argv[1]).getroot()
    out = []
    print("ROOT", root.tag, "children:", [(c.tag, c.get("id")) for c in root][:40])
    outline(root, 0, int(sys.argv[2]) if len(sys.argv) > 2 else 3, out)
    print("\n".join(out))
