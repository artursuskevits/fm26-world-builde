"""Minimal stdlib PDF text extraction (FlateDecode streams, ToUnicode CMaps). For reading public regulation PDFs.

Usage: pdf_text.py file.pdf out.txt
"""
import re
import sys
import zlib
from pathlib import Path


def objects(data):
    for m in re.finditer(rb"(\d+)\s+0\s+obj(.*?)endobj", data, re.S):
        yield int(m.group(1)), m.group(2)


def stream_of(body):
    m = re.search(rb"stream\r?\n(.*?)\r?\nendstream", body, re.S)
    if not m:
        return None
    s = m.group(1)
    if b"FlateDecode" in body:
        try:
            return zlib.decompressobj().decompress(s)
        except zlib.error:
            return None
    return s


def load_all(data):
    objs = dict(objects(data))
    # expand object streams
    for n, body in list(objs.items()):
        if b"/ObjStm" in body:
            raw = stream_of(body)
            if raw is None:
                continue
            first = int(re.search(rb"/First\s+(\d+)", body).group(1))
            head = raw[:first].split()
            pairs = [(int(head[i]), int(head[i + 1])) for i in range(0, len(head), 2)]
            for i, (num, off) in enumerate(pairs):
                end = pairs[i + 1][1] if i + 1 < len(pairs) else len(raw) - first
                objs[num] = raw[first + off:first + end]
    return objs


def parse_cmap(txt):
    cmap = {}
    for block in re.findall(rb"beginbfchar(.*?)endbfchar", txt, re.S):
        for a, b in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            cmap[int(a, 16)] = bytes.fromhex(b.decode()).decode("utf-16-be", "ignore")
    for block in re.findall(rb"beginbfrange(.*?)endbfrange", txt, re.S):
        for a, b, c in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            start, end, dst = int(a, 16), int(b, 16), int(c, 16)
            for i in range(start, end + 1):
                cmap[i] = chr(dst + i - start)
    return cmap


def extract(path):
    data = Path(path).read_bytes()
    objs = load_all(data)
    fonts = {}  # font object number -> (cmap, two_byte)
    for n, body in objs.items():
        m = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", body)
        if m and int(m.group(1)) in objs:
            raw = stream_of(objs[int(m.group(1))])
            if raw:
                fonts[n] = (parse_cmap(raw), b"/Type0" in body)
    names = {}  # resource name -> font obj (best effort, global)
    for body in objs.values():
        for fd in re.findall(rb"/Font\s*<<(.*?)>>", body, re.S):
            for nm, ref in re.findall(rb"/([A-Za-z0-9_+\-]+)\s+(\d+)\s+0\s+R", fd):
                names[nm] = int(ref)
        m = re.search(rb"/Font\s+(\d+)\s+0\s+R", body)
        if m and int(m.group(1)) in objs:
            for nm, ref in re.findall(rb"/([A-Za-z0-9_+\-]+)\s+(\d+)\s+0\s+R", objs[int(m.group(1))]):
                names[nm] = int(ref)
    out = []
    for n in sorted(objs):
        raw = stream_of(objs[n]) if b"stream" in objs[n] else None
        if not raw or b"BT" not in raw or b"ET" not in raw:
            continue
        cmap, two = {}, False
        line = []
        for tok in re.finditer(rb"/([A-Za-z0-9_+\-]+)\s+[\d.]+\s+Tf|\[(.*?)\]\s*TJ|(\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f]*>)\s*Tj|(T\*|Td|TD|Tm)", raw, re.S):
            if tok.group(1):
                f = names.get(tok.group(1))
                cmap, two = fonts.get(f, ({}, False))
            elif tok.group(4):
                if tok.group(4) in (b"T*",) or tok.group(4) in (b"Td", b"TD"):
                    line.append(" ")
            else:
                chunk = tok.group(2) if tok.group(2) is not None else tok.group(3)
                for s in re.findall(rb"\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f]*>", chunk):
                    if s.startswith(b"<"):
                        h = s[1:-1].decode()
                        step = 4 if two else 2
                        codes = [int(h[i:i + step], 16) for i in range(0, len(h) - step + 1, step)]
                    else:
                        b = re.sub(rb"\\([()\\])", rb"\1", s[1:-1])
                        codes = list(b)
                    line.append("".join(cmap.get(c, chr(c) if 31 < c < 256 else "") for c in codes))
        out.append("".join(line))
    return "\n".join(out)


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(extract(sys.argv[1]), encoding="utf-8")
    print("chars:", len(Path(sys.argv[2]).read_text(encoding="utf-8")))
