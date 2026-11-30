# Minimal manual experiments (few clicks) — what you do, what I do afterwards

Goal: obtain real editor XML exports that contain competition / rules changes, so the diff/patch toolkit can analyse them.
All steps use only the official Pre-Game Editor. Nothing here touches the game, saves or existing editor data.
Status of every UI label below that I have not seen myself is marked (unverified).

## Preparation (1 command, no clicks) — optional but makes Experiment A possible
```powershell
powershell -NoProfile -File scripts/manual_experiment_prepare.ps1
```
Copies copies of 3 mods to `Documents\Sports Interactive\Football Manager 26\editor data\zz_research_*.fmf` (so the editor's Load dialog lists them). Undo later: `scripts/manual_experiment_cleanup.ps1`.

## Experiment A — does a competition-only mod appear in the XML export? (~12 clicks)
Why: `Remove international friendly v4.0.fmf` (16 KB, header flag 0x00 → probably *no* database records, HYPOTHESIS) is the smallest likely carrier of competition/fixture changes.
Editor must have **no pending Database Changes** (otherwise File > Import/Load may be disabled — VERIFIED for Import).
1. **Baseline:** `File` → `Export` → type `a0_baseline` → `Save` → `Ok`. (4 clicks)
2. **Load the mod:** `File` → `Load Editor Data...` → click `zz_research_remove_friendly` → `Load` (unverified exact button name). (4 clicks)
3. **Export:** `File` → `Export` → type `a1_remove_friendly` → `Save` → `Ok`. (4 clicks)
4. Tell me both file names (they are written next to each other; the dialog may use either `Documents\Sports Interactive\Editor 26\editor data` or `...\Football Manager 26\editor data` — I search both).
What I do: `cli.py diff a0 a1`, look for a `<list id="files">` payload or new record types; if the export contains no competition data → conclusion "competition XML is **not** in the export; only the editor's XML editor / FMF carries it" (still valuable).
Variant: repeat steps 2–3 with `zz_research_uefa_super_league` (112 KB, flag 0x00) or `zz_research_tower_of_icarus` (56 KB, flag 0x03) — each costs the same 8 clicks (baseline reused after `Clear`/reload; if Load is additive just reload the editor first).

## Experiment B — change exactly one Advanced Rule (~15 clicks)
Use a throw-away editor session (do not Save as FMF afterwards).
1. `File` → `Export` → `b0_baseline` (4 clicks).
2. `Rules` → `Add Nation Rules` → choose a nation, e.g. Finland (unverified: dialog layout). If the menu item `Convert To Advanced Rules` becomes enabled click it (it was greyed out in my session, HYPOTHESIS: needs a rules object selected).
3. In the rules tree open the competition's **Squad Selection / Registration** (unverified label) and change **one number by one** (e.g. maximum squad size or foreign players in match squad). Press Tab to commit.
4. `File` → `Export` → `b1_one_rule_changed` (4 clicks).
5. Tell me the two names. I diff them, extract a patch and re-apply it to other exports.
Stop and tell me instead of continuing if an unexpected dialog appears (e.g. "rules test failed").

## Experiment C — same as B for substitutions / home-grown (only after B works)
Repeat B changing (C1) number of substitutes, (C2) a home-grown requirement. Each is 8 more clicks.

## What counts as success
- A/B exports differ from baseline in a way the diff tool describes (new `files` entries, new record types, list operations).
- The toolkit regenerates the modified export from the baseline with the extracted patch (catalog `generated_equals_modified: true`).
- Editor import of the generated file shows the same change (PENDING until you let me drive or you tell me what you see).
