# Analysis of the nine available mods (no decoding of any container)

Method: (1) public Steam Workshop page text (`research/workshop_pages/summary.txt`), (2) file names/sizes, (3) structural FMF header facts only (`src/fm26wb/fmf_header.py`, output `research/fmf_headers.txt`). I did **not** decrypt/decompress or guess the inner content.

## Structural facts (VERIFIED on 12 FMF files incl. my 2)
- Common layout: `02 01 'afe.' 08 00 00 <u24 LE = payload length> 00 00 00 00 00 11 00 00 00 00 00 00 00 | flag byte(s) | 10 00 00 00 10 00 00 00 ...`; total size = payload length + 178…221 bytes; at **payload_length + 18** every file contains the 4-byte sequence `28 B5 2F FD` (a standard-compression magic) — a small trailing block. Not examined further (instruction: do not look inside).
- Header byte at offset 25 (the 2nd flag byte in `00 03 10 00`) is **0x03 for 10 files and 0x00 for exactly two: `Remove international friendly v4.0` and `UEFA Super League`**. HYPOTHESIS (consistent with all 12 files, unproven): bit field "contains database changes" — files with 0x00 would carry only competition/rules data. My own Globe files (database changes only) have 0x03, which supports but does not prove it.

## Per-mod assessment
| File | Size | Source / declared content | Flag | Competition changes? |
|---|---|---|---|---|
| Remove international friendly v4.0 | 16 KB | local file (Downloads); name says it removes international friendlies; FMScout comments on Tower of Icarus say v3 "removed international friendlies" | 0x00 | **very likely** (fixtures/competition rules; likely no db records) |
| UEFA Super League | 112 KB | local file (editor lists author nigeljordan); a competition | 0x00 | **very likely** (new competition + rules) |
| Tower of Icarus by Nimrod v4.0 | 56 KB | local file (Downloads); FMScout: Swiss-style league of 128 clubs | 0x03 | **very likely** (competitions + Advanced Rules; also db records for team swaps) |
| Estonia D6 | 253 KB | Workshop 3604032698: Premier League … Second B League, Lower Leagues, 3 cups | 0x03 | **yes** (declared leagues & cups) |
| Fussball-Ligasystem Deutschland (German Football League System) | 668 KB | Workshop 3603345060: Bundesliga … 6th level, DFB-Pokal, Supercup, 22 Verbandspokale, U19 league; needs new career | 0x03 | **yes** |
| France (D4) | 15 KB | Workshop 3599719525: title only | 0x03 | **probable** (a division; description empty) |
| FMInside – Real Club & Competition names | 3.1 MB | Workshop 3592274382: description empty | 0x03 | **probable renames only** (name data, "Competition names") — rules unlikely |
| FMInside Real Media Pack | 1.1 MB | Workshop 3599674476: 2400 media sources | 0x03 | no (database records) |
| FMInside Real Agents Pack | 811 KB | Workshop 3599675697: 160 agents | 0x03 | no (database records) |
| The FMUpdate – August 26 | 1.1 MB | Workshop 3781238067: data update | 0x03 | unknown; probably database updates |

Best first targets for the XML-export experiment: **Remove international friendly** (smallest, flag 0x00) then **UEFA Super League**, then **Tower of Icarus**.

## Licensing / safety
All files are copies in `research/mods_copy/`; originals untouched; nothing redistributed; Tower of Icarus file was provided by the user from their Downloads (author: Nimrod).
