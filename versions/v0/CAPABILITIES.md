# CAPABILITIES — what is proven, what is not

| Capability | Status | Evidence / note |
|---|---|---|
| Editor exports `db_changes` XML | VERIFIED | E01–E04, `samples/` |
| Editor imports XML (only when no pending changes) | VERIFIED | E06 |
| XML → editor → FMF save | VERIFIED | E05/E06, `samples/globe_poc_v0.fmf` |
| Generate XML for a new Club from JSON | VERIFIED | `src/fm26wb/builder.py`; 21/21 properties round-trip |
| Property ids = 4CC ASCII codes | VERIFIED | decoded from export |
| Object ref = random_id<<32 \| unique_id; Nation/City refs = id·(2³²+1) | VERIFIED | E02/E04 |
| Club: name, short/6/3-letter names, year founded, reputation, nation, city | VERIFIED | E04 |
| Club finances: balance, transfer budget, weekly payroll budget | VERIFIED | E04 |
| Club infrastructure: training, youth facilities/coaching/recruitment/importance, corporate, attendance | VERIFIED | E04 |
| Editing existing clubs (same property records, existing id) | HYPOTHESIS | same format expected; needs an experiment with a real club id and the existing `odvl` values |
| Stadium creation (table 21) | DOCUMENTED (FMME), not verified | next experiment |
| Placing a club in a competition | HYPOTHESIS | club has a "Competitions" sub-page; competition membership may live in comps XML rather than db_changes |
| Players / staff creation | DOCUMENTED (FMME: person table, `dcty`) | not verified |
| Competition rules / Advanced Rules / Swiss | DOCUMENTED that editor has them (strings: `swiss_system`, `import_squad_registration_date_ranges`, ...); XML in comps.dbc/FMF | not examined; separate from `db_changes` (HYPOTHESIS) |
| Per-club nationality caps / continent minimum | UNKNOWN | see ROADMAP; likely UNSUPPORTED natively; fallback: external Python squad validator on CSV/HTML exports |
| Disable auto-generated squad on new career | UNKNOWN | to test: club with 0 players imported → start career; some databases use "not_registered"/"fake" edt flags (DOCUMENTED, unclear semantics) |
| Currency: € vs £ | HYPOTHESIS | UI shows £, stored raw |
| Game test career / multi-season sim | NOT PERFORMED | |

Licensing: FMME, Retro-FM-Workbench, football-manager-xml-converter carry no license → their code is not reused; only publicly observable facts were cross-checked.
