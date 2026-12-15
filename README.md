<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/antislop-gdocs-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/antislop-gdocs-banner-light.svg">
    <img src="assets/antislop-gdocs-banner-light.svg" alt="antislop-gdocs" width="100%" />
  </picture>
</p>

<div align="center">

# Anti-Slop for Google Docs

<code>agy plugin install https://github.com/DivandraKusuma/antislop-gdocs</code>

[Before &amp; After](#before-and-after) · [Bad Headings](#12-bad-heading-formats) · [Install](#install) · [What's Inside](#whats-inside) · [Usage Modes](#usage-modes) · [FAQ](#faq)

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)](skills/antislop-gdocs/scripts/detect.py)
[![Zero Dependencies](https://img.shields.io/badge/deps-zero%20(stdlib)-2ea44f?style=flat-square)](skills/antislop-gdocs/scripts/deslop.py)
[![Multilingual](https://img.shields.io/badge/languages-any%20(en%20%2B%20id)-1A73E8?style=flat-square)](skills/antislop-gdocs/references/slop.json)
[![MIT license](https://img.shields.io/badge/license-MIT-f4c430?style=flat-square)](LICENSE)

</div>

---

**antislop-gdocs** is an editorial and formatting filter an AI agent reads before drafting, syncing, or auditing a Google Doc. It strips invisible Unicode watermarks, em dashes, decorative horizontal rules, AI buzzwords, Markdown-to-Docs leaks, and broken heading formats, enforces justified body paragraphs (`JUSTIFIED`) plus numbered `HEADING_5`/`HEADING_6` captions with surrounding narration for automatic List of Tables and List of Figures, and runs two zero-dependency Python tools (`deslop.py` and `detect.py`) in any language.

## Before and after

One engineering proposal brief, tested without `antislop-gdocs` and with it, so the difference in both prose and Google Docs structure is visible side by side.

| **Before: without `antislop-gdocs`** | **After: with `antislop-gdocs`** |
|:--|:--|
| <a href="assets/compare/before-doc.svg"><img src="assets/compare/before-doc.svg" alt="Before: Google Doc with chatbot opener, emoji colon-reveal heading, skipped H2 to H4 level, missing fake bold heading in Document Outline, raw GitHub alert leak, and HR spam" width="100%"></a> | <a href="assets/compare/after-doc.svg"><img src="assets/compare/after-doc.svg" alt="After: Clean Google Doc with proper H1 to H2 outline, Answer-First prose with concrete metrics, and an auto-fitted table" width="100%"></a> |
| Chatbot wrapper, emoji + colon-reveal headings, skipped levels (`1.1.1.1`), fake bold headings invisible in the Document Outline, horizontal divider spam, raw `> [!NOTE]` syntax, and `15.6 FLAGGED`. | Clean `H1 -> H2` Document Outline, zero horizontal lines, justified Answer-First prose, `HEADING_5` table caption with lead-in and follow-up narration, and `81.4 PASS (+65.8)`. |

<br>

<details>
<summary>Click here for the exact <code>detect.py</code> 6-check score diff (15.6 FLAGGED -&gt; 81.4 PASS)</summary>

Run directly against [sloppy-doc.md](skills/antislop-gdocs/examples/sloppy-doc.md) and [clean-doc.md](skills/antislop-gdocs/examples/clean-doc.md):

```text
GDOCS ANTI-SLOP PANEL  -  sloppy-doc.md  [en]
==================================================================
  HEADING HYGIENE    #.....................   3.0
                     emoji-heading (1x), colon-reveal-heading (2x), trailing-punct-heading (1x), numbered-prefix-clutter (1x), ...
  DOC FORMATTING     ......................   0.0
                     github-alert-leak (1x), inline-header-bullets (3x), chatbot-artifacts (1x), horizontal-rule (4x)
  FINGERPRINT        ###...................  15.4
                     1 invisible, 2 em dash, 0 '--', 0 hard space, 0 quoted phrase(s)
  SLOP DENSITY       ......................   0.0
                     [en] 20 stock term(s), 12.0/100 words (a myriad of, comprehensive, cutting-edge, delve, ...)
  BURSTINESS         ##############........  65.9
                     variation 0.49 across 17 sentences (want 0.45+)
  VOICE & STRUCTURE  ################......  72.0
                     1 structural tell(s), 3 concrete marker(s), 46% bullet lines [not-just, uniform-bullets]
------------------------------------------------------------------
  CRAFT SCORE        ###...................  15.6   FLAGGED

  Weakest signal: DOC FORMATTING. Fix that first.


GDOCS ANTI-SLOP PANEL  -  clean-doc.md  [en]
==================================================================
  HEADING HYGIENE    ###################### 100.0
                     clean hierarchy (5 heading(s), 0 issues)
  DOC FORMATTING     ###################### 100.0
                     no horizontal rules, leaks, or uncaptioned tables/figures
  FINGERPRINT        ###################### 100.0
                     0 invisible, 0 em dash, 0 '--', 0 hard space, 0 quoted phrase(s)
  SLOP DENSITY       ###################### 100.0
                     [en] 0 stock term(s), 0.0/100 words
  BURSTINESS         ##############........  62.8
                     variation 0.48 across 18 sentences (want 0.45+)
  VOICE & STRUCTURE  ###################### 100.0
                     0 structural tell(s), 37 concrete marker(s), 22% bullet lines
------------------------------------------------------------------
  CRAFT SCORE        ##################....  81.4   PASS

  15.6 FLAGGED  ->  81.4 PASS   (+65.8)
```

</details>

## 12 bad heading formats

Headings in Google Docs drive the Document Outline, `#heading=` deep links, and `gdocs readonly toc`. Full rules and `gdocs` CLI fixes live in [bad-headings.md](skills/antislop-gdocs/references/bad-headings.md).

| Bad heading format | Example | Fix |
|:--|:--|:--|
| Decorative emojis | `## 🚀 Launch Timeline` | `## Launch timeline` |
| Colon-reveal clickbait | `## The Silent Killer: Slow Builds` | `## Why CI builds take 18 minutes` |
| Empty template titles | `## Overview`, `## Key Takeaways` | Name the real claim or decision |
| Fake bold headings | `**Rollout phases**` (Normal Text) | Apply real `HEADING_2` Named Style |
| Skipped levels / multi-H1 | `# Title` straight to `### Storage` | Step `H1 -> H2 -> H3` cleanly |
| Over-fragmented H3 soup | Five 1-sentence H3 blocks in a row | Merge into substantive H2 sections |
| ALL CAPS shouting | `## EXECUTIVE SUMMARY` | Natural sentence case |
| Mechanical Title Case | `## Comprehensive Analysis Of Risks` | Sentence case for H2/H3 |
| Trailing colon / wrapper | `## Section 1: Background:` | `## Background` |
| Deep `1.2.3.4` numbering | `#### 2.1.3.4 Token Expiry` | Drop deep decimal prefixes |
| Inline-header bullet walls | `- **Speed:** Faster queries.` | Connected prose or 2-column table |
| Vague label-only headings | `## Details`, `## Things to consider` | Put domain nouns in the heading |

## Install

`antislop-gdocs` ships as a standard Antigravity plugin and skill folder with zero external Python dependencies (Python 3.8+ standard library only).

### Antigravity - Plugin

```bash
agy plugin install https://github.com/DivandraKusuma/antislop-gdocs
```

### The skills directory

```bash
npx skills add DivandraKusuma/antislop-gdocs
```

### Manual global install

Copy `skills/antislop-gdocs/` into your global Antigravity skills directory:

- **Windows (PowerShell):**
  ```powershell
  Copy-Item -Recurse "skills\antislop-gdocs" "$env:USERPROFILE\.gemini\config\skills\antislop-gdocs"
  ```
- **macOS / Linux:**
  ```bash
  cp -R skills/antislop-gdocs ~/.gemini/config/skills/antislop-gdocs
  ```

### Local CLI quickstart

```bash
# Clean invisible watermarks, em dashes, heading emojis, and stock slop
python skills/antislop-gdocs/scripts/deslop.py draft.md --report -o clean.md

# Score before vs after (PASS requires overall >= 70 and every check >= 55)
python skills/antislop-gdocs/scripts/detect.py draft.md clean.md

# Force language explicitly if needed (auto | en | id | any)
python skills/antislop-gdocs/scripts/detect.py draft.md --lang id
```

## What's inside

| File | Covers | Pick it for |
|:--|:--|:--|
| [SKILL.md](skills/antislop-gdocs/SKILL.md) | 18 rules (`GD-01..18`), Document Read dials, `gdocs` workflow, Delivery Gate | Core instructions loaded by the agent |
| [bad-headings.md](skills/antislop-gdocs/references/bad-headings.md) | 12 bad Google Docs heading patterns + `gdocs` CLI fixes | Fixing broken outlines and heading styles |
| [docs-slop-patterns.md](skills/antislop-gdocs/references/docs-slop-patterns.md) | Markdown-to-Docs leaks, prose slop, multilingual calques, human markers | Rewriting AI prose without stripping voice |
| [slop.json](skills/antislop-gdocs/references/slop.json) | 18 invisible chars, heading/leak regexes, `en` + `id` lexicons | Customizing vocabulary or adding languages |
| [deslop.py](skills/antislop-gdocs/scripts/deslop.py) | Deterministic cleaner + diagnostic reporter (code/URL safe) | Stripping machine artifacts before editing |
| [detect.py](skills/antislop-gdocs/scripts/detect.py) | 6-check local scoring panel (`0-100`, `--json`, before/after delta) | Verifying draft quality before publishing |

## Usage modes

`antislop-gdocs` runs in two modes depending on where the document is in its lifecycle:

- **During** guides drafting and Markdown-to-Docs imports from the first paragraph: declare the Document Read dials, run `deslop.py` and `detect.py` locally until `PASS`, push via `gdocs`, run `auto-fit-tables`, and verify the live outline with `readonly toc`.
- **After** audits an existing `docs.google.com` link: reads the doc and `readonly toc`, reports findings in chat using a terse 1-line format (`#<N> [SEVERITY] GD-XX | <Section> | <Problem> -> <Proposed Fix>`), waits for your approval, and protects unresolved comment threads before editing.

## Multilingual support

- `HEADING HYGIENE`, `DOC FORMATTING`, `FINGERPRINT`, `BURSTINESS`, and `VOICE & STRUCTURE` work across Latin, accented Latin, Cyrillic, Arabic, and CJK scripts without assuming English vocabulary or contractions.
- Built-in slop lexicons ship for **English (`en`)** and **Indonesian (`id`)** in [slop.json](skills/antislop-gdocs/references/slop.json).
- Any other language runs universal checks automatically (`[any]`) instead of forcing English replacements onto your draft, and you can add your own language key under `"lexicons"` in `slop.json`.

## FAQ

**Is `antislop-gdocs` a style guide?**
No. It is an editorial and structural filter. It stops broken headings, formatting leaks, and AI clichés while leaving tone, fonts, and color direction to your Document Read.

**Does `antislop-gdocs` turn Google Docs prose into terse caveman fragments?**
No. It borrows Answer-First openings, micro-filler cleanup, verbatim payload/negation rules, and 1-line chat audit reporting, while keeping Google Docs prose in full natural sentences.

**Does `detect.py` call GPTZero, Originality, or Turnitin?**
No. All six checks run locally on your machine using Python's standard library. Nothing is uploaded, it cannot promise third-party detector verdicts, and it never claims text is "undetectable".

**Will it overwrite comments on a shared Google Doc?**
Hard Gate rule `GD-06` requires checking `gdocs readonly read` for open comments first and asking before mutating in place, offering a new tab or targeted `mutate sed` updates instead.

<hr>

<p align="center"><em>"antislop-gdocs strips the robot out of your Google Docs.<br>
Clean outlines, honest numbers, and real formatting.<br>
The voice and decisions stay yours."</em></p>

<hr>

## Credits

- [anti-slop](https://github.com/miqdadbadjuber/anti-slop) for the 3-tier rules, purpose test, Delivery Gate, and README structure.
- `ig-human` from [instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) for the executable local cleaner and scored detection panel.
- `caveman` and `caveman-review` for the Answer-First (BLUF), verbatim payload/negation, micro-filler cleanup, and 1-line chat audit format principles.

## License

MIT: [LICENSE](LICENSE)
