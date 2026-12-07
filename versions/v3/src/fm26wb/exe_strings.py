"""Read-only static string extraction from a binary (editor.exe) filtered by keywords; output sorted unique."""
import re, sys
def strings(path, minlen=5):
    d = open(path, 'rb').read()
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, d):
        yield m.group().decode('ascii')
if __name__ == '__main__':
    path, pat = sys.argv[1], re.compile(sys.argv[2], re.I)
    out = sorted({s for s in strings(path) if pat.search(s) and len(s) < 160})
    print('\n'.join(out))
