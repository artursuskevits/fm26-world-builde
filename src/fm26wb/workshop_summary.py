"""Extract title/description from saved public Steam Workshop HTML pages (research/workshop_pages)."""
import glob
import html
import io
import os
import re

root = os.path.join(os.path.dirname(__file__), "..", "..", "research", "workshop_pages")
out = io.open(os.path.join(root, "summary.txt"), "w", encoding="utf-8")
for f in sorted(glob.glob(os.path.join(root, "*.html"))):
    t = open(f, encoding="utf-8", errors="ignore").read()
    title = re.search(r'<div class="workshopItemTitle">(.*?)</div>', t, re.S)
    desc = re.search(r'id="highlightContent">(.*?)</div>', t, re.S) or re.search(r'<div class="workshopItemDescription"[^>]*>(.*?)</div>', t, re.S)
    d = re.sub(r"<br\s*/?>", "\n", desc.group(1)) if desc else ""
    d = html.unescape(re.sub(r"<[^>]+>", "", d)).strip()
    size = re.findall(r'<div class="detailsStatRight">([^<]+)</div>', t)[:3]
    out.write("== %s | %s | stats=%s\n%s\n\n" % (os.path.basename(f), html.unescape(title.group(1)).strip() if title else "?", size, d[:1800]))
out.close()
