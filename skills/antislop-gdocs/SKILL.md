---
name: antislop-gdocs
description: >-
  Filter AI slop out of Google Docs in any language. Use when creating,
  drafting, importing Markdown to, formatting, reviewing, or auditing a Google
  Doc (docs.google.com or gdocs CLI), fixing bad heading formats (emojis,
  colon-reveals, fake bold headings, skipped levels, template names), cleaning
  Markdown-to-Docs leaks, or when the user asks to humanize, de-slop, or check
  if a Google Doc sounds AI-generated. Pair with the gdocs skill when mutating
  or reading Google Docs.
---

# antislop-gdocs

`antislop-gdocs` is an editorial and formatting filter for Google Docs. It works alongside the `gdocs` plugin so every document you draft, sync, or audit reads like a real person wrote it and navigates cleanly in Google Docs, in **any language**.

Instructions below are in English; when drafting or auditing a non-English Google Doc, keep all edits in the document's own language and natural register. Never translate a document to English just to apply these rules.

Two executable Python tools live in `scripts/`. Use them on every draft and audit. Do not eyeball this.

```bash
python scripts/deslop.py draft.md --report -o clean.md
python scripts/detect.py draft.md clean.md
```

---

## Two Usage Modes

Determine the mode before editing:

1. **DURING (Drafting or Syncing):** Use when writing a new Google Doc, converting Markdown (`gdocs mutate import-md` / `sync`), or drafting a new tab. Apply the Document Read, run `deslop.py` and `detect.py` locally until `PASS`, then push to Google Docs and verify layout.
2. **AFTER (Auditing an Existing Google Doc):** Use when reviewing a `docs.google.com` link the user already has.
   - Read the doc and outline first (`gdocs readonly read DOC_ID`, `gdocs readonly toc DOC_ID`, `gdocs readonly structure DOC_ID`).
   - Run `detect.py` and `deslop.py --report` on the exported Markdown.
   - Present a numbered findings list in chat using a terse 1-line-per-finding format grouped by severity (`HIGH` Hard Gate, `MEDIUM` Purpose-Gate, `LOW` Quality Locks):
     `#<N> [SEVERITY] GD-XX | <Section> | <Problem> -> <Proposed Fix>`
   - Keep the chat audit list terse to save tokens, while keeping the Google Doc itself in full, natural human prose (never write caveman fragments into a Google Doc).
   - **Stop and ask the user** which numbered items to fix before modifying the document. If the doc has unresolved collaborator comments, offer to apply edits in a new tab or via surgical `mutate sed` so comment anchors stay intact.

---

## Document Read & Three Dials

Before drafting or restructuring a Google Doc, declare one line stating the editorial target:

> Reading this as: `<doc kind>` for `<audience>`, in `<language>`, dial `TONE <1-3> / DENSITY <1-3> / RHYTHM <1-3>`.

| Dial | 1 | 2 | 3 |
| :--- | :--- | :--- | :--- |
| **TONE** | Direct operational (RFC, runbook, postmortem) | Clear collaborative (proposal, PRD, status) | Expressive narrative (memo, newsletter, brief) |
| **DENSITY** | Compact scannable reference | Substantive paragraphs + supporting tables | Deep long-form prose |
| **RHYTHM** | Predictable template (status logs, weekly syncs) | Prose-first with surgical callouts/tables | Varied section shapes across the doc |

---

## Mandatory Rules (`GD-01` to `GD-18`)

See [references/bad-headings.md](./references/bad-headings.md) for the 12 bad heading formats and [references/docs-slop-patterns.md](./references/docs-slop-patterns.md) for full Before/After examples and multilingual guidance.

### Tier 1: Hard Gate (absolute, zero exceptions)
- **GD-01 — No Em Dashes (`—`) or Spaced `--`:** Replace with periods, commas, colons, or parentheses. *(Exception: if the user's own writing sample deliberately uses em dashes, name the rule and ask whether to keep them.)*
- **GD-02 — Zero Markdown-to-Docs Leaks & Zero Horizontal Rules:** Never push raw `> [!NOTE]`, `$$LaTeX$$`, HTML tags, literal `**`, or pageless `page-break` no-ops into Google Docs. **FORBIDDEN by default:** decorative full-width horizontal divider lines (`---` or `{"op":"horizontal-rule"}`), unless the user explicitly asks for a divider line. Separate sections using heading `space_above` (16-24pt) instead.
- **GD-03 — No Invisible Watermarks or Chatbot Artifacts:** Strip zero-width/format chars (`U+200B`, `U+FEFF`, `U+202F`, etc.) and delete chat wrappers (`"Certainly!"`, `"I hope this helps!"`, `"As an AI..."`).
- **GD-04 — Real Numbers & Verbatim Payload:** Never invent statistics, dates, or benchmarks; use real sources or explicit `[ADD REAL DATA]` placeholders. During any deslop or rewrite pass, preserve exact numbers, dates, URLs, commands, file paths, API/system names, and **negations** (`not`, `never`, `no`, `only`, `except`, `tidak`, `bukan`, `jangan`, `kecuali`) verbatim. Clarity and accuracy always beat compression.
- **GD-05 — No Fabricated Testimonials or Quotes:** Never invent stakeholder quotes, customer names, or fake attribution.
- **GD-06 — Preserve Comment Anchors & Tabs:** Check `gdocs readonly read` for open comments before editing. Never blindly `--replace-all` a doc that has active review comments.
- **GD-07 — Honest Heading Hierarchy & Auto Caption Levels:** Use real Google Docs Heading styles (`HEADING_1`..`HEADING_3`) for sections, never fake bold-only Normal Text paragraphs, never skip section levels (`H1 -> H3`), and keep at most one H1/Title. Reserve **`HEADING_5`** strictly for numbered table titles (`Table N. ...` / `Tabel N. ...`, placed ABOVE tables) and **`HEADING_6`** strictly for numbered figure titles (`Figure N. ...` / `Gambar N. ...`, placed BELOW images) so generating List of Tables (*Daftar Tabel*) and List of Figures (*Daftar Gambar*) is automatic.

### Tier 2: Purpose-Gate (allowed only with a written reason)
- **GD-08 — Bad Heading Hygiene:** No decorative emojis (`🚀`), no ALL CAPS shouting headings, no trailing colons/periods, no `Section 1:` clutter, no colon-reveal clickbait (`The Silent Killer: ...`), and no empty template names (`Overview`, `Key Takeaways`, `Conclusion`) unless a formal spec requires them.
- **GD-09 — Dose Cap on Callout Boxes (Zero HRs):** Zero horizontal rules by default (see `GD-02`). Cap shaded `paragraph_bg_color` callouts at 1-2 per document.
- **GD-10 — Restrained Boldface & Quotes:** Do not mechanically bold every key term or wrap ordinary words in scare quotes.
- **GD-11 — Functional Icons/Badges Only:** Status pills or colored table cells (`#d9ead3`, `#fff2cc`, `#f4cccc`) are allowed only when encoding real status.
- **GD-12 — Intentional H3/H4 Depth:** Only use H3 when an H2 has 4+ paragraphs and distinct subtopics. Avoid 1-sentence H3 slide-deck soup.
- **GD-13 — Deliberate Palette, Typography & Justified Body Alignment:** Do not autopilot every doc to `#1a73e8` Clean Blue + Roboto + `Confidential` footer; match the Document Read. In `mutate batch`, set `"alignment": "JUSTIFIED"` in `set-default-style` for narrative body paragraphs, and set `"alignment": "START"` explicitly on headings (`HEADING_1`..`HEADING_3`) and code blocks so headings never stretch awkwardly.
  ```json
  {"op":"set-default-style","font_family":"Lato","font_size":11,"text_color":"#202124","line_spacing":115,"alignment":"JUSTIFIED"}
  ```
  Style `HEADING_5` (tables) and `HEADING_6` (figures) via `gdocs mutate format-named-styles`:
  ```bash
  gdocs mutate format-named-styles DOC_ID --style-type HEADING_5 --font-size 10 --text-color "#3c4043" --weight 700
  gdocs mutate format-named-styles DOC_ID --style-type HEADING_6 --font-size 10 --text-color "#5f6368" --weight 400
  ```

### Tier 3: Quality Locks (craft & consistency)
- **GD-14 — Table & Figure Captions, Auto-Fit & Surrounding Narration:** Every table and every image must follow the 4-part frame: (1) lead-in prose referencing its number (`Table 1` / `Tabel 1` or `Figure 1` / `Gambar 1`), (2) numbered `HEADING_5` caption ABOVE each table or `HEADING_6` caption BELOW each image, (3) `gdocs mutate auto-fit-tables DOC_ID` on tables, and (4) follow-up narration after the table/caption explaining what the visual shows or decides. Never place an uncaptioned table or image with no follow-up prose.
- **GD-15 — Answer First, Prose Backbone & Section Variety:** Open each major section with the decision, finding, or core point before background (BLUF). Keep one clear idea per sentence for operational steps, and do not turn arguments into bullet lists or repeat `heading -> paragraph -> table` identically across sections.
- **GD-16 — Plain Language Over AI Vocabulary & Micro-Fillers:** Cut temporal runways (`"In today's fast-paced world"`, `"Di era digital yang serba cepat"`), hollow buzzwords (`delve`, `leverage`, `seamless`, `robust`, `krusial`, `komprehensif`), and empty micro-fillers (`basically`, `actually`, `simply`, `really`, `just` when empty; Indonesian `sebenarnya`, `pada dasarnya`, `hanya sekadar`) without breaking natural voice.
- **GD-17 — Natural Rhythm Over Formula:** Cut `"It's not just X, it's Y"`, forced triads, `"The result?"`, participial tack-ons, and summary echoes.
- **GD-18 — Honest Placeholders & Links:** Always verify links (`gdocs readonly get-url`) and surface missing facts instead of papering over them.

---

## Six-Check Scoring Panel (`detect.py`)

`detect.py` computes 6 local heuristics (0–100 each; `overall = 60% mean + 40% min`; `PASS` requires `overall >= 70` and every check `>= 55`):

| Check | What it catches | Works across languages? |
| :--- | :--- | :--- |
| **HEADING HYGIENE** | Emojis, colon reveals, template titles, ALL CAPS, trailing punctuation, `Section N:`, multiple H1s, skipped levels, H3 soup, fake bold headings, mechanical Title Case | Yes |
| **DOC FORMATTING** | Horizontal rules (`---`), `> [!NOTE]`, `$$LaTeX$$`, raw HTML, uncaptioned tables/images or missing follow-up narration, `- **Label:**` bullet walls, emoji bullets, bold overuse, chatbot wrappers | Yes |
| **FINGERPRINT** | Invisible Unicode `Cf` watermarks, em dashes, `--`, non-standard spaces, excessive scare quotes | Yes |
| **SLOP DENSITY** | Stock words/phrases in `references/slop.json` (`en` and `id` built-in; universal checks for any other language) | Built-in `en`/`id` + universal |
| **BURSTINESS** | Prose sentence-length variation (coefficient of variation across Latin, accented, Cyrillic, Arabic, CJK scripts) | Yes |
| **VOICE & STRUCTURE** | Structural tells, bullet-heavy arguments, uniform bullet lengths, concrete numbers/dates/URLs | Yes |

**Honest scope statement:** These are local heuristics run entirely on your machine. Nothing is uploaded. They are **not** GPTZero, Originality, Copyleaks, or Turnitin, and they cannot guarantee external detector verdicts. Never claim a document is "undetectable".

---

## Order of Operations (with `gdocs`)

1. **Pull or draft locally:**
   - Existing doc: `gdocs readonly export DOC_ID --format md --output /tmp/doc.md` and `gdocs readonly toc DOC_ID`.
   - New doc: save Markdown draft locally in scratch/temp first.
2. **Auto-clean machine artifacts:**
   ```bash
   python scripts/deslop.py /tmp/doc.md --report -o /tmp/doc-clean.md
   ```
3. **Rewrite flagged items manually:** Read sections 5–7 of the `deslop.py` report (bad headings, Markdown leaks, structural tells). Rewrite headings and prose in the document's original language.
4. **Score and verify delta:**
   ```bash
   python scripts/detect.py /tmp/doc.md /tmp/doc-clean.md
   ```
   Fix the weakest signal named by `detect.py` until verdict is `PASS`. (If 3+ passes still read stiff, rewrite from scratch rather than tweaking words.)
5. **Apply to Google Docs:**
   - New doc / tab: `gdocs mutate import-md` or `gdocs mutate batch`, followed by `gdocs mutate format-named-styles` and `gdocs mutate auto-fit-tables DOC_ID`.
   - Collaborative doc with comments: apply targeted `gdocs mutate sed` replacements or write to a new tab after user approval.
6. **Verify live doc:** Run `gdocs readonly toc DOC_ID` to confirm Document Outline hierarchy, export PNG pages (`gdocs readonly export DOC_ID --format png --page N`) when visual layout changed, and give the user the clickable `https://docs.google.com/document/d/.../edit` link from `gdocs readonly get-url`.

---

## Voice Calibration

If the user supplies a writing sample of their own:
1. Study its sentence lengths, vocabulary, formality, and recurring transitions.
2. Match the user's actual voice rather than flattening it to sterile neutral prose.
3. Preserve human markers (specific ticket IDs, exact figures, candid trade-offs, mixed sentence cadence).

---

## Delivery Gate (Mandatory)

Before presenting the finished Google Doc or audit, verify all applicable items and include a concise **PASS/FAIL report** backed by concrete evidence:

- **Full report** (for new docs or full audits):
  - `GD-01..07` Hard Gate: zero em dashes, zero Markdown leaks, zero decorative horizontal rules (`---` / `horizontal-rule`), zero invisible chars, zero fabricated metrics/quotes, comment safety verified, clean heading hierarchy (`HEADING_1..3` sections + `HEADING_5`/`HEADING_6` captions verified via `readonly toc`).
  - `GD-08..13` Purpose-Gate: headings follow [bad-headings.md](./references/bad-headings.md), callouts <= 2, body paragraphs `"alignment": "JUSTIFIED"` (`"START"` on headings), palette/typography justified by Document Read.
  - `GD-14..18` Craft & `detect.py` Score: `detect.py` reached `PASS` (quote exact `CRAFT SCORE` and weakest check), every table and image has a numbered `H5`/`H6` title + lead-in + follow-up narration + `auto-fit-tables`, clickable Google Doc URL included.
- **Scoped report** (for small section edits): report every touched rule plus `detect.py` score on the edited section, and note `Untouched blocks: N/A`.
