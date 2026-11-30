# Batch FMF → XML with official means — findings

| Question | Result | Status |
|---|---|---|
| Does `editor.exe` read command-line arguments? | Imports `GetCommandLineW`/`CommandLineToArgvW`; the only option-like string found is `--disable_threading_optimisations` (engine switch). No `-import/-export/-convert/-load/--help/usage` strings in `editor.exe` (static scan, `src/fm26wb/exe_strings.py`) | DOCUMENTED (absence of evidence) |
| Is there a documented CLI/headless export? | None found in public sources searched | HYPOTHESIS: no CLI |
| Editor-side scripting / startup files | strings mention `create_comps_dbc`, `check_in_comps_dbc`, `export_fmm_database`, `xml_file_to_replace`, `include_debug_in_xml`, `compress_xml_files`, `encrypt_xml_files`, `cache_xml`, `exported_xml`, `imported_xml` — internal settings of the "comps dbc" builder, no evidence they are user-facing switches | DOCUMENTED strings, unknown use |
| Official per-file route | `File > Load Editor Data` (FMF) then `File > Export` (XML); `Merge Editor Data (Database Changes Only)` for merging | VERIFIED menu items exist; load→export chain PENDING (manual experiment A) |
| Can the game/Steam do it | not needed | — |

Conclusion: batch conversion = repeat the 2-step GUI sequence per file (≈8 clicks each) — automatable with GUI scripting once the screen is free; there is no verified command-line path. We will **not** use memory access or container decoding.
