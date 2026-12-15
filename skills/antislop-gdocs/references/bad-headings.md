# Bad Heading Formats in Google Docs

Headings in Google Docs are navigation infrastructure, not decorative banners. They drive the left-hand Document Outline, `#heading=` deep links, and `gdocs readonly toc`. When AI generates a document, headings usually fail in one of two ways: they adopt chat-assistant styling (emojis, clickbait colons, ALL CAPS), or they break Google Docs structure (bold Normal Text instead of real Heading styles, skipped levels, micro-section soup).

Use this reference to audit and fix all 12 bad heading formats.

---

## 1. Emoji-Decorated Headings

- **Bad:** `## 🚀 Launch Timeline` or `## 💡 Key Insights ✅`
- **Why it fails:** Decorative emojis turn a technical or operational doc into a LinkedIn post. They also clutter the Google Docs Outline sidebar and can cause UTF-16 offset drift if you target text manually.
- **Good:** `## Launch timeline` or `## Q3 rollout schedule`
- **gdocs fix:** `deslop.py` strips heading emojis automatically on Markdown drafts. For an existing doc, run `gdocs mutate sed DOC_ID -e 's/🚀 //'`.

## 2. Colon-Reveal / Metaphor Clickbait Headings

- **Bad:** `## The Silent Killer: Why Our Builds Are Slow` or `## Beyond the Dashboard: Rethinking Reporting`
- **Why it fails:** The first half performs for attention and the second half actually names the topic. Readers scanning the Document Outline want the topic immediately.
- **Good:** `## Why CI builds take 18 minutes` or `## Reporting latency bottlenecks`
- **Not a ban:** Literal label headings like `Starter: for teams up to 5` or `Proposal 1: Cache build artifacts` are clear labels, not metaphor reveals.
- **gdocs fix:** Rename via `gdocs mutate sed DOC_ID -e 's/The Silent Killer: Why Our Builds Are Slow/Why CI builds take 18 minutes/'`.

## 3. Empty Template Section Names

- **Bad:** `## Introduction`, `## Overview`, `## Key Takeaways`, `## Final Thoughts`, `## Conclusion` (or Indonesian `## Pendahuluan`, `## Ringkasan Eksekutif`, `## Kesimpulan`, `## Penutup`)
- **Why it fails:** A reader opening the Google Docs Outline sees five identical labels that could belong to any document on earth. `Key Takeaways` and `Conclusion` usually repeat what the reader just read or pad the ending with generic optimism.
- **Good:** Name what the section actually decides or covers: `## Why we are migrating Postgres before Q4`, `## Three blockers on the billing team`, `## Next steps and owners`.
- **Not a ban:** Fixed-convention formats (academic papers, formal legal briefs, RFCs with mandated sections) keep their required headings.
- **gdocs fix:** Inspect `gdocs readonly toc DOC_ID` and rewrite generic section titles to state the claim or scope.

## 4. Fake Headings (Bold Normal Text Instead of Heading Styles)

- **Bad:** A standalone paragraph formatted as `**Rollout phases**` (`NORMAL_TEXT` + bold) instead of `HEADING_2`.
- **Why it fails:** Visually it looks like a heading, so agents think they styled the doc. In Google Docs, fake headings vanish from the Document Outline, break `gdocs readonly toc`, and cannot be linked via `gdocs readonly get-url DOC_ID --heading "..."`.
- **Good:** Apply a real `HEADING_2` or `HEADING_3` style in `mutate batch` or use `##` / `###` in Markdown before `import-md`.
- **gdocs fix:** Run `gdocs readonly toc DOC_ID` and compare against `gdocs readonly read DOC_ID`. Convert standalone bold paragraphs to `HEADING_2` / `HEADING_3` using `mutate batch` and configure document-wide typography with `mutate format-named-styles`.

## 5. Skipped Heading Levels and Multiple H1s

- **Bad:** Jumping from `# Project Plan` (H1) straight to `### Storage options` (H3), or putting `#` on every major section.
- **Why it fails:** Skipped levels break nested outline indentation in Google Docs and screen-reader navigation. Multiple H1s confuse the document title with section headers (and `gdocs readonly export --format md` has to demote extra H1s).
- **Good:** Reserve `TITLE` (or a single H1) for the document name at the top. Use H2 for every major section, H3 only when a long H2 genuinely needs subtopics.
- **gdocs fix:** Verify hierarchy with `gdocs readonly toc DOC_ID`.

## 6. Over-Fragmented H3/H4 Slide-Deck Soup

- **Bad:** Four consecutive H3 headings, each holding one 2-line paragraph or a 3-bullet list.
- **Why it fails:** Fragmenting thin ideas into tiny sub-headings makes a Google Doc read like converted presentation slides and bloats the Document Outline.
- **Good:** Keep H2 sections dense and substantive (3+ sentences per paragraph). Only introduce H3 when a section exceeds ~4 paragraphs and splits into distinct subtopics. Use bold lead-ins inside bullets or prose instead of creating 1-sentence H3s.
- **gdocs fix:** Merge micro-sections under their parent H2, then tune spacing with `space_above: 16` on H2s instead of adding sub-headings.

## 7. ALL CAPS Shouting Headings

- **Bad:** `## EXECUTIVE SUMMARY`, `## KEY METRICS AND DELIVERABLES`
- **Why it fails:** All-caps headings in body sections feel aggressive, reduce word-shape scannability, and often trigger AI-template detectors.
- **Good:** `## Executive summary` or `## Delivery targets for Q3`
- **Not a ban:** Short uppercase acronyms inside a heading (`## API rate limits`, `## SLA targets`) stay uppercase.

## 8. Mechanical Title Case on Long Section Headings

- **Bad:** `## Comprehensive Analysis Of Customer Onboarding Dropoff Across Regions`
- **Why it fails:** Capitalizing every word (including prepositions) on 6-to-12-word section headings is a classic LLM habit that slows down reading.
- **Good:** Sentence case for section headings (`## Why customers drop off during onboarding`). Reserve concise Title Case only for the main document Title if the brand/doc style calls for it.

## 9. Trailing Colons, Periods, and Redundant Wrappers

- **Bad:** `## Next steps:`, `## Section 1: Background`, `## Part 2 - Architecture`, `## Bab 1: Pendahuluan`
- **Why it fails:** Headings are labels, not sentences or table-of-contents prefixes. Trailing colons and `Section N:` wrappers add visual noise without aiding navigation.
- **Good:** `## Next steps`, `## Background`, `## Architecture`
- **gdocs fix:** `deslop.py` strips trailing colons/periods automatically; remove `Section N:` prefixes manually or via `mutate sed`.

## 10. Numbered-to-Death Deep Hierarchies

- **Bad:** `#### 2.1.3.4 Edge case handling for expired tokens`
- **Why it fails:** Four-level decimal numbering (`2.1.3.4`) makes internal docs, memos, and proposals feel like bureaucratic compliance manuals.
- **Good:** Unless writing an ISO spec, legal contract, or numbered RFC, keep at most 1 level of numbering on numbered proposals (`### 1. Cache session tokens locally`) and leave deeper items unnumbered.

## 11. Inline-Header Bullet Walls Pretending to Be Subheadings

- **Bad:** Replacing real subheadings or prose with five bullets shaped like:
  - **Scalability:** The system scales horizontally across zones.
  - **Reliability:** Automatic failover keeps uptime high.
  - **Security:** Encryption protects user data at rest.
- **Why it fails:** The bold prefix mostly restates the sentence after the colon. Stacked together, it reads as machine-generated filler rather than an argument or structured data.
- **Good:** Write a connected paragraph explaining how the system handles scale, failover, and encryption, or put real specs into a 2-column table.

## 12. Vague Label-Only Headings

- **Bad:** `## Details`, `## Things to consider`, `## Information`, `## Hal-hal yang perlu diperhatikan`
- **Why it fails:** A heading that carries zero domain nouns forces the reader to read the paragraph just to learn what the section is about.
- **Good:** `## Migration window and rollback steps`, `## Cost comparison: Cloud Run vs GKE`

---

## Heading Decision Table

| Element | Google Docs Style | Recommended Case | When to Use |
| :--- | :--- | :--- | :--- |
| Document name | `TITLE` (or single H1) | Concise Title or Sentence case | Once at top of document (24–30pt, left-aligned) |
| Major section | `HEADING_2` (or H1 if no Title style) | Sentence case | 4–7 substantive sections per doc (`alignment: "START"`) |
| Subtopic | `HEADING_3` | Sentence case | Only when an H2 has 4+ paragraphs and 2+ distinct subtopics |
| Minor item | Bold lead-in or list/table | Sentence case | Instead of creating H4 soup |
| Table title | `HEADING_5` | Sentence case | Placed **above** every table (`Table N. ...` / `Tabel N. ...`) for automatic List of Tables |
| Figure title | `HEADING_6` | Sentence case | Placed **below** every image (`Figure N. ...` / `Gambar N. ...`) for automatic List of Figures |

## Automatic List of Tables & Figures Setup

Reserving `HEADING_1`..`HEADING_3` for body sections and `HEADING_5`/`HEADING_6` for captions keeps your main Document Outline clean while letting Google Docs, Word exports, or `gdocs readonly toc` extract a dedicated List of Tables (*Daftar Tabel*) and List of Figures (*Daftar Gambar*) automatically:

```bash
# Table captions (HEADING_5): 10pt bold, placed ABOVE each table
gdocs mutate format-named-styles DOC_ID --style-type HEADING_5 --font-size 10 --text-color "#3c4043" --weight 700

# Figure captions (HEADING_6): 10pt regular/italic, placed BELOW each image
gdocs mutate format-named-styles DOC_ID --style-type HEADING_6 --font-size 10 --text-color "#5f6368" --weight 400
```
