"""Probe the FMF container (read-only analysis of COPIES). Prints header, tries zlib at every plausible offset, entropy."""
import sys, zlib, math, collections
def entropy(b):
    if not b: return 0
    c = collections.Counter(b); n = len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
def main(p):
    d = open(p,'rb').read()
    print(p, len(d), 'bytes; head', d[:32].hex(' '))
    print('entropy %.3f' % entropy(d[64:]))
    hits = []
    for off in range(0, min(len(d), 4096)):
        if d[off] == 0x78 and d[off+1] in (0x01,0x5e,0x9c,0xda):
            try:
                o = zlib.decompressobj().decompress(d[off:off+200000])
                if len(o) > 16: hits.append((off, len(o), o[:60]))
            except Exception: pass
    print('zlib hits:', hits[:5])
if __name__ == '__main__':
    for p in sys.argv[1:]: main(p)
