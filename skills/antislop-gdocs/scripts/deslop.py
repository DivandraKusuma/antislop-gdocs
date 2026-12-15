#!/usr/bin/env python3
"""
deslop.py - strip deterministic AI fingerprints and bad heading clutter from a Google Doc draft.

Passes (in order):
  1. INVISIBLE        Delete zero-width/format chars; normalize weird Unicode spaces.
  2. TYPOGRAPHY       Em dash -> comma, spaced double-hyphen -> comma, en dash -> hyphen/comma,
                      ellipsis -> three dots.
  3. HEADING CLEANUP  Remove decorative emojis and trailing colons/periods from headings;
                      collapse excessive blank lines.
  4. LEXICAL          Replace stock slop words/phrases in the detected language (en/id),
                      preserving capitalization while leaving code blocks and URLs untouched.

Structural tells, bad heading hierarchy (skipped levels, fake bold headings, template names,
colon reveals), and Markdown-to-Docs leaks are FLAGGED for human/agent judgement, never
blindly rewritten.

Usage:
  python deslop.py draft.md --report
  python deslop.py draft.md -o clean.md --report
  python deslop.py draft.md --lang id --json
  cat draft.md | python deslop.py - --no-lexical
"""

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEX = os.path.normpath(os.path.join(HERE, "..", "references", "slop.json"))

CODE_FENCE_RE = re.compile(r"(```[\s\S]*?```|~~~[\s\S]*?~~~)")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
TABLE_CAPTION_RE = re.compile(
    r"^#{5}\s+(?:Table|Tabel|Tabla|Tableau|Tabelle|\u8868)\s+\d+(?:\.\d+)?[.:]?\s+\S+",
    re.IGNORECASE,
)
FIGURE_CAPTION_RE = re.compile(
    r"^#{6}\s+(?:Figure|Fig\.|Gambar|Figura|Abbildung|\u56f3|\u56fe)\s+\d+(?:\.\d+)?[.:]?\s+\S+",
    re.IGNORECASE,
)
PLAIN_TABLE_CAP_RE = re.compile(
    r"^\*{0,2}(?:Table|Tabel|Tabla|Tableau|Tabelle|\u8868)\s+\d+(?:\.\d+)?[.:]\s+\S+",
    re.IGNORECASE,
)
PLAIN_FIGURE_CAP_RE = re.compile(
    r"^\*{0,2}(?:Figure|Fig\.|Gambar|Figura|Abbildung|\u56f3|\u56fe)\s+\d+(?:\.\d+)?[.:]\s+\S+",
    re.IGNORECASE,
)
IMAGE_LINE_RE = re.compile(r"^\s*!\[[^\]]*\]\([^)]+\)\s*$")
HR_LINE_RE = re.compile(r"^\s*(?:---+|___+|\*\*\*+)\s*$")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|[\s:|\-]+\|\s*$")
EMOJI_CHAR_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2700-\u27BF\uFE0F]")
SENT_SPLIT_RE = re.compile(r"[^.!?\u3002\uff01\uff1f\n]+[.!?\u3002\uff01\uff1f]*")

EN_STOP = {
    "the", "and", "is", "are", "was", "were", "for", "that", "with", "this",
    "from", "have", "has", "will", "can", "not", "your", "our", "you", "they",
}
ID_STOP = {
    "yang", "dan", "di", "ke", "dari", "untuk", "dengan", "ini", "itu", "pada",
    "adalah", "akan", "dapat", "tidak", "kami", "kita", "anda", "atau", "juga",
    "sebagai", "dalam", "tersebut", "karena", "oleh",
}

TITLE_CASE_SMALL = {
    "a", "an", "and", "as", "at", "but", "by", "for", "in", "nor", "of", "on",
    "or", "the", "to", "up", "via", "vs", "dan", "di", "ke", "dari", "untuk",
    "yang", "pada", "dengan",
}


def load_lexicon(path=DEFAULT_LEX):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def detect_language(text):
    """Lightweight stopword classifier returning 'en', 'id', or 'any'."""
    tokens = re.findall(r"[^\W\d_]+", text.lower(), re.UNICODE)
    if not tokens:
        return "any"
    en_hits = sum(1 for t in tokens if t in EN_STOP)
    id_hits = sum(1 for t in tokens if t in ID_STOP)
    total = max(len(tokens), 1)
    if id_hits >= 3 and id_hits > en_hits and (id_hits / total) >= 0.03:
        return "id"
    if en_hits >= 3 and en_hits >= id_hits and (en_hits / total) >= 0.03:
        return "en"
    return "any"


def _cp(spec):
    if "-" in spec:
        a, b = spec.split("-")
        return (int(a[2:], 16), int(b[2:], 16))
    return int(spec[2:], 16)


def protect_spans(text):
    """Stash fenced code, inline code, and URLs so passes never mutate them."""
    stash_list = []

    def _stash(pattern, s):
        def repl(m):
            idx = len(stash_list)
            stash_list.append(m.group(0))
            return f"\x00PROT{idx}\x00"
        return pattern.sub(repl, s)

    text = _stash(CODE_FENCE_RE, text)
    text = _stash(INLINE_CODE_RE, text)
    text = _stash(URL_RE, text)
    return text, stash_list


def restore_spans(text, stash_list):
    for i in range(len(stash_list) - 1, -1, -1):
        text = text.replace(f"\x00PROT{i}\x00", stash_list[i])
    return text


def pass_invisible(text, lex):
    hits = []
    for entry in lex.get("invisible", []):
        cp = _cp(entry["cp"])
        if isinstance(cp, tuple):
            pattern = "[" + re.escape(chr(cp[0])) + "-" + re.escape(chr(cp[1])) + "]"
        else:
            pattern = re.escape(chr(cp))
        n = len(re.findall(pattern, text))
        if n:
            hits.append({"name": f"{entry['cp']} {entry['name']}", "count": n, "action": entry["action"]})
            text = re.sub(pattern, "" if entry["action"] == "delete" else " ", text)
    stray = [c for c in text if unicodedata.category(c) == "Cf"]
    if stray:
        hits.append({"name": "other invisible Cf chars", "count": len(stray), "action": "delete"})
        text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return text, hits


def pass_typography(text, lex):
    hits = []
    for entry in lex.get("typographic", []):
        ch = entry["from"]
        n = text.count(ch)
        if not n:
            continue
        hits.append({"name": f"{ch} {entry['name']}", "count": n, "to": entry["to"].strip() or "(space)"})
        if ch == "—":
            text = re.sub(r"\s*—\s*", ", ", text)
        elif ch == "–":
            text = re.sub(r"\s*–\s*(?=\d)", "-", text)
            text = re.sub(r"\s+–\s+", ", ", text)
            text = text.replace("–", "-")
        else:
            text = text.replace(ch, entry["to"])

    spaced_dd = len(re.findall(r"\s--\s", text))
    if spaced_dd:
        hits.append({"name": "spaced double-hyphen (--)", "count": spaced_dd, "to": ","})
        text = re.sub(r"\s+--\s+", ", ", text)

    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*\n", "\n", text)
    return text, hits


def pass_heading_cleanup(text):
    """Strip leading/trailing decorative emojis and trailing colons/periods on headings."""
    hits = []
    emoji_removed = 0
    punct_removed = 0
    out_lines = []
    for line in text.splitlines():
        m = HEADING_RE.match(line)
        if m:
            hashes, title = m.group(1), m.group(2)
            cleaned = EMOJI_CHAR_RE.sub("", title)
            cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
            if cleaned != title:
                emoji_removed += 1
            title = cleaned
            if title.endswith((":", ".")) and not title.endswith("..."):
                title = title[:-1].rstrip()
                punct_removed += 1
            out_lines.append(f"{hashes} {title}" if title else line)
        else:
            out_lines.append(line)

    if emoji_removed:
        hits.append({"name": "Decorative emoji in heading", "count": emoji_removed, "to": "(stripped)"})
    if punct_removed:
        hits.append({"name": "Trailing colon/period in heading", "count": punct_removed, "to": "(stripped)"})

    text = "\n".join(out_lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text, hits


def pass_horizontal_rules(text):
    """Remove decorative horizontal rule lines (---, ___, ***) outside YAML frontmatter."""
    lines = text.splitlines()
    fm_end = -1
    if lines and lines[0].strip() == "---":
        for j in range(1, min(len(lines), 30)):
            if lines[j].strip() == "---":
                fm_end = j
                break

    removed = 0
    out_lines = []
    for idx, line in enumerate(lines):
        if idx <= fm_end:
            out_lines.append(line)
            continue
        if HR_LINE_RE.match(line):
            removed += 1
            continue
        out_lines.append(line)

    hits = []
    if removed:
        hits.append({"name": "Decorative horizontal rule (---)", "count": removed, "to": "(removed)"})

    cleaned = "\n".join(out_lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned, hits


def _match_case(src, repl):
    if not repl:
        return repl
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def pass_lexical(text, lex, lang):
    hits = []
    bucket = lex.get("lexicons", {}).get(lang)
    if not bucket:
        return text, hits

    entries = sorted(
        bucket.get("phrases", []) + bucket.get("words", []),
        key=lambda e: len(e["find"]),
        reverse=True,
    )
    for entry in entries:
        find = entry["find"]
        pattern = re.compile(r"\b" + re.escape(find).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
        found = pattern.findall(text)
        if not found:
            continue
        hits.append({
            "find": find,
            "replace": entry["replace"] or "(deleted)",
            "count": len(found),
            "family": entry["family"],
        })
        text = pattern.sub(lambda m: _match_case(m.group(0), entry["replace"]), text)

    # Clean up punctuation artifacts left by phrase deletions, preserving markdown indents/headings
    text = re.sub(r"(?m)^(\s*(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+)?)[,.;:]+\s*", r"\1", text)
    text = re.sub(r"([ \t]){2,}", " ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r",\s*([,.;:!?])", r"\1", text)
    text = re.sub(r"([.!?])\s*,+", r"\1", text)
    text = text.replace("...", "\x00ELL\x00")
    text = re.sub(r"\.\s*\.+", ".", text)
    text = re.sub(r"([!?])\s*\.", r"\1", text)
    text = text.replace("\x00ELL\x00", "...")
    text = re.sub(r"(?m)^[ \t]+$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text, hits


def restore_capitals(original, text):
    starts = re.findall(r"(?:^|[.!?]\s+|\n)\s*([A-Za-z])", original)
    if not starts or sum(1 for c in starts if c.isupper()) * 2 < len(starts):
        return text
    return re.sub(
        r"(?:^|(?<=[.!?] )|(?<=[.!?]\n)|(?<=\n))\s*([a-z])",
        lambda m: m.group(0)[:-1] + m.group(1).upper(),
        text,
    )


def analyze_headings(text, lex):
    """Detect all 12 bad-heading categories without auto-rewriting prose titles."""
    findings = []
    # Regex-based heading tells (skip ones auto-cleaned if no longer present)
    for tell in lex.get("heading_tells", []):
        try:
            matches = re.findall(tell["regex"], text)
        except re.error:
            continue
        if matches:
            findings.append({
                "id": tell["id"],
                "name": tell["name"],
                "count": len(matches),
                "severity": tell.get("severity", "MEDIUM"),
                "fix": tell["fix"],
            })

    lines = text.splitlines()
    headings = []
    structural_headings = []
    for idx, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if m:
            entry = (idx, len(m.group(1)), m.group(2).strip())
            headings.append(entry)
            if not (TABLE_CAPTION_RE.match(line) or FIGURE_CAPTION_RE.match(line)):
                structural_headings.append(entry)

    # Multiple H1s
    h1s = [h for h in structural_headings if h[1] == 1]
    if len(h1s) > 1:
        findings.append({
            "id": "multiple-h1",
            "name": f"Multiple H1 headings ({len(h1s)} found)",
            "count": len(h1s) - 1,
            "severity": "MEDIUM",
            "fix": "Use a single H1 for the document title and H2 for major sections.",
        })

    # Skipped heading levels (ignoring valid H5 table / H6 figure caption headings)
    skipped = 0
    for i in range(1, len(structural_headings)):
        prev_lvl = structural_headings[i - 1][1]
        curr_lvl = structural_headings[i][1]
        if curr_lvl - prev_lvl > 1:
            skipped += 1
    if skipped:
        findings.append({
            "id": "skipped-heading-level",
            "name": "Skipped heading hierarchy level",
            "count": skipped,
            "severity": "HIGH",
            "fix": "Step section headings sequentially (H1 -> H2 -> H3); reserve H5/H6 for Table/Figure captions.",
        })

    # Over-fragmented tiny H3/H4 soup
    tiny_subs = 0
    for i, (line_idx, lvl, _) in enumerate(structural_headings):
        if lvl in (3, 4):
            end_idx = structural_headings[i + 1][0] if i + 1 < len(structural_headings) else len(lines)
            section_text = " ".join(lines[line_idx + 1:end_idx]).strip()
            wc = len(section_text.split())
            if 0 < wc < 25:
                tiny_subs += 1
    if tiny_subs >= 3:
        findings.append({
            "id": "fragmented-h3-soup",
            "name": f"Over-fragmented H3/H4 sections ({tiny_subs} micro-sections < 25 words)",
            "count": tiny_subs,
            "severity": "MEDIUM",
            "fix": "Merge tiny H3/H4 fragments into substantive H2 sections or clean lists.",
        })

    # Fake bold-only headings (standalone **Heading** line not ending with sentence punctuation)
    fake_bold = 0
    for i, line in enumerate(lines):
        s = line.strip()
        if re.match(r"^\*\*[^*\n]{3,75}\*\*$", s):
            inner = s[2:-2].strip()
            if not inner.endswith((".", "!", "?", ":", ";")):
                prev_blank = (i == 0 or not lines[i - 1].strip())
                next_blank = (i + 1 == len(lines) or not lines[i + 1].strip())
                if prev_blank and next_blank:
                    fake_bold += 1
    if fake_bold:
        findings.append({
            "id": "fake-bold-heading",
            "name": "Fake bold-only heading instead of real Heading style",
            "count": fake_bold,
            "severity": "HIGH",
            "fix": "Convert standalone **Bold** lines to real H2/H3 headings so TOC and #heading= links work.",
        })

    # Mechanical Title Case on H2+ structural headings (4+ words)
    mech_tc = 0
    for _, lvl, title in structural_headings:
        if lvl < 2:
            continue
        words = re.findall(r"[A-Za-z]+", title)
        if len(words) < 4:
            continue
        non_small = [w for w in words[1:] if w.lower() not in TITLE_CASE_SMALL]
        if len(non_small) >= 3:
            cap_ratio = sum(1 for w in non_small if w[0].isupper() and not w.isupper()) / len(non_small)
            if cap_ratio >= 0.85:
                mech_tc += 1
    if mech_tc >= 2:
        findings.append({
            "id": "mechanical-title-case",
            "name": "Mechanical Title Case on section headings",
            "count": mech_tc,
            "severity": "LOW",
            "fix": "Use natural sentence case for H2/H3 section headings instead of capitalizing every word.",
        })

    return findings


def analyze_tables_and_figures(text):
    """Verify every table and image has a numbered H5/H6 caption and follow-up narration."""
    clean_text = CODE_FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    lines = clean_text.splitlines()
    n_lines = len(lines)

    def _prev_nonempty(idx):
        for j in range(idx - 1, -1, -1):
            if lines[j].strip():
                return j, lines[j]
        return -1, ""

    def _next_nonempty(idx):
        for j in range(idx + 1, n_lines):
            if lines[j].strip():
                return j, lines[j]
        return -1, ""

    def _is_prose(ln):
        if not ln.strip():
            return False
        if HEADING_RE.match(ln) or IMAGE_LINE_RE.match(ln) or TABLE_ROW_RE.match(ln) or HR_LINE_RE.match(ln):
            return False
        return True

    uncap_tbl = 0
    tbl_not_h5 = 0
    tbl_no_narr = 0
    uncap_fig = 0
    fig_not_h6 = 0
    fig_no_narr = 0

    i = 0
    while i < n_lines:
        # Detect Markdown table block: header row followed by |---| separator row
        if i + 1 < n_lines and TABLE_ROW_RE.match(lines[i]) and TABLE_SEP_RE.match(lines[i + 1]) and "-" in lines[i + 1]:
            start_idx = i
            end_idx = i + 1
            while end_idx + 1 < n_lines and TABLE_ROW_RE.match(lines[end_idx + 1]):
                end_idx += 1

            _, prev_ln = _prev_nonempty(start_idx)
            if TABLE_CAPTION_RE.match(prev_ln):
                pass
            elif PLAIN_TABLE_CAP_RE.match(prev_ln.strip()):
                tbl_not_h5 += 1
            else:
                uncap_tbl += 1

            _, next_ln = _next_nonempty(end_idx)
            if not _is_prose(next_ln):
                tbl_no_narr += 1

            i = end_idx + 1
            continue

        # Detect Markdown image line
        if IMAGE_LINE_RE.match(lines[i]):
            next_idx, next_ln = _next_nonempty(i)
            if next_idx != -1 and FIGURE_CAPTION_RE.match(next_ln):
                _, after_cap = _next_nonempty(next_idx)
                if not _is_prose(after_cap):
                    fig_no_narr += 1
            elif next_idx != -1 and PLAIN_FIGURE_CAP_RE.match(next_ln.strip()):
                fig_not_h6 += 1
                _, after_cap = _next_nonempty(next_idx)
                if not _is_prose(after_cap):
                    fig_no_narr += 1
            else:
                uncap_fig += 1
            i += 1
            continue

        i += 1

    flags = []
    if uncap_tbl:
        flags.append({
            "id": "uncaptioned-table",
            "name": f"Table without numbered H5 title above it ({uncap_tbl}x)",
            "count": uncap_tbl,
            "fix": "Add a numbered H5 title above each table (e.g. '##### Table 1. ...' or '##### Tabel 1. ...').",
        })
    if tbl_not_h5:
        flags.append({
            "id": "table-caption-not-h5",
            "name": f"Table title not styled as H5 ({tbl_not_h5}x)",
            "count": tbl_not_h5,
            "fix": "Style table title as H5 (##### Tabel N. / Table N.) so Daftar Tabel / List of Tables is automatic.",
        })
    if tbl_no_narr:
        flags.append({
            "id": "table-missing-narration",
            "name": f"Table missing follow-up narration paragraph ({tbl_no_narr}x)",
            "count": tbl_no_narr,
            "fix": "Add a prose paragraph after the table interpreting what the rows show.",
        })
    if uncap_fig:
        flags.append({
            "id": "uncaptioned-figure",
            "name": f"Image without numbered H6 title below it ({uncap_fig}x)",
            "count": uncap_fig,
            "fix": "Add a numbered H6 title below each image (e.g. '###### Figure 1. ...' or '###### Gambar 1. ...') followed by narration.",
        })
    if fig_not_h6:
        flags.append({
            "id": "figure-caption-not-h6",
            "name": f"Image title not styled as H6 ({fig_not_h6}x)",
            "count": fig_not_h6,
            "fix": "Style image title as H6 (###### Gambar N. / Figure N.) below the image so Daftar Gambar / List of Figures is automatic.",
        })
    if fig_no_narr:
        flags.append({
            "id": "figure-missing-narration",
            "name": f"Image missing follow-up narration paragraph ({fig_no_narr}x)",
            "count": fig_no_narr,
            "fix": "Add a prose paragraph after the figure caption interpreting the visual.",
        })
    return flags


def scan_diagnostics(text, lex):
    heading_flags = analyze_headings(text, lex)

    doc_flags = []
    for leak in lex.get("doc_leaks", []):
        try:
            n = len(re.findall(leak["regex"], text))
        except re.error:
            continue
        if n:
            doc_flags.append({"id": leak["id"], "name": leak["name"], "count": n, "fix": leak["fix"]})

    # Horizontal rule lines (banned by default in Google Docs)
    clean_no_code = CODE_FENCE_RE.sub("", text)
    hr_count = len(re.findall(r"(?m)^\s*(?:---+|___+|\*\*\*+)\s*$", clean_no_code))
    if hr_count >= 1:
        doc_flags.append({
            "id": "horizontal-rule",
            "name": f"Decorative horizontal rule line ({hr_count} found)",
            "count": hr_count,
            "fix": "Remove horizontal divider lines; use heading space_above (16-24pt) instead.",
        })

    doc_flags.extend(analyze_tables_and_figures(text))

    struct_flags = []
    for s in lex.get("structures", []):
        try:
            n = len(re.findall(s["regex"], text, re.MULTILINE))
        except re.error:
            continue
        if n:
            struct_flags.append({"id": s["id"], "name": s["name"], "count": n, "fix": s["fix"]})

    # Uniform prose sentence length
    prose_lines = [
        ln for ln in text.splitlines()
        if ln.strip()
        and not HEADING_RE.match(ln)
        and not re.match(r"^\s*\|.*\|\s*$", ln)
        and not re.match(r"^\s*[-*•]\s+", ln)
        and not re.match(r"^\s*\d+[.)]\s+", ln)
    ]
    prose = " ".join(prose_lines)
    sents = [s.strip() for s in SENT_SPLIT_RE.findall(prose) if len(s.split()) > 2]
    if len(sents) >= 4:
        lens = [len(s.split()) for s in sents]
        mean = statistics.mean(lens)
        cv = (statistics.pstdev(lens) / mean) if mean else 0.0
        if cv < 0.35:
            struct_flags.append({
                "id": "uniform-sentence-length",
                "name": f"Uniform sentence length (CV {cv:.2f})",
                "count": len(lens),
                "fix": "Vary rhythm: split one long explanation, combine two short flat sentences.",
            })

    return {
        "headings": heading_flags,
        "doc_leaks": doc_flags,
        "structures": struct_flags,
    }


def deslop(text, lex, lang="auto", run_lexical=True):
    detected_lang = detect_language(text) if lang == "auto" else lang
    raw_for_case = text

    protected, stash_list = protect_spans(text)
    protected, inv = pass_invisible(protected, lex)
    protected, typo = pass_typography(protected, lex)
    protected, head_clean = pass_heading_cleanup(protected)
    protected, fmt_clean = pass_horizontal_rules(protected)

    if run_lexical and detected_lang in lex.get("lexicons", {}):
        protected, lexi = pass_lexical(protected, lex, detected_lang)
        protected = restore_capitals(raw_for_case, protected)
    else:
        lexi = []

    cleaned = restore_spans(protected, stash_list).strip() + "\n"
    diag = scan_diagnostics(cleaned, lex)

    report = {
        "language": detected_lang,
        "invisible": inv,
        "typography": typo,
        "heading_cleanup": head_clean,
        "formatting_cleanup": fmt_clean,
        "lexical": lexi,
        "heading_flags": diag["headings"],
        "doc_leaks": diag["doc_leaks"],
        "structures": diag["structures"],
    }
    return cleaned, report


def render_report(report, out=sys.stderr):
    def header(title):
        print(f"\n{title}\n" + "-" * len(title), file=out)

    auto_count = (
        sum(h["count"] for h in report["invisible"])
        + sum(h["count"] for h in report["typography"])
        + sum(h["count"] for h in report["heading_cleanup"])
        + sum(h["count"] for h in report.get("formatting_cleanup", []))
        + sum(h["count"] for h in report["lexical"])
    )
    flag_count = (
        len(report["heading_flags"])
        + len(report["doc_leaks"])
        + len(report["structures"])
    )

    header(f"ANTISLOP-GDOCS REPORT  [lang: {report['language']}]")
    print(f"{auto_count} machine artifact(s) cleaned, {flag_count} item(s) flagged for review", file=out)

    if report["invisible"]:
        header("1. INVISIBLE CHARACTERS CLEANED")
        for h in report["invisible"]:
            print(f"  {h['count']:>3}x  {h['name']} -> {h['action']}", file=out)

    if report["typography"]:
        header("2. TYPOGRAPHY NORMALIZED")
        for h in report["typography"]:
            print(f"  {h['count']:>3}x  {h['name']} -> {h['to']}", file=out)

    if report["heading_cleanup"] or report.get("formatting_cleanup"):
        header("3. HEADINGS & FORMATTING AUTO-CLEANED")
        for h in report["heading_cleanup"] + report.get("formatting_cleanup", []):
            print(f"  {h['count']:>3}x  {h['name']} -> {h['to']}", file=out)

    if report["lexical"]:
        header("4. SLOP LEXICON REPLACED")
        for h in report["lexical"]:
            print(f"  {h['count']:>3}x  {h['find']} -> {h['replace']}  [{h['family']}]", file=out)

    if report["heading_flags"]:
        header("5. BAD HEADING FORMATS FLAGGED (rewrite manually)")
        for h in report["heading_flags"]:
            print(f"  [{h['severity']}] {h['count']}x {h['name']}\n         Fix: {h['fix']}", file=out)

    if report["doc_leaks"]:
        header("6. GOOGLE DOCS LEAKS FLAGGED (fix before import/sync)")
        for h in report["doc_leaks"]:
            print(f"  {h['count']:>3}x  {h['name']}\n         Fix: {h['fix']}", file=out)

    if report["structures"]:
        header("7. STRUCTURAL TELLS FLAGGED (rewrite manually)")
        for h in report["structures"]:
            print(f"  {h['count']:>3}x  {h['name']}\n         Fix: {h['fix']}", file=out)

    if auto_count == 0 and flag_count == 0:
        header("CLEAN")
        print("  No machine artifacts or structural tells found.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Clean deterministic AI slop and flag Google Docs structural tells.")
    ap.add_argument("input", nargs="?", default="-", help="Markdown/text file, or - for stdin")
    ap.add_argument("-o", "--out", help="Write cleaned text to file instead of stdout")
    ap.add_argument("--report", action="store_true", help="Print cleanup + diagnostic report to stderr")
    ap.add_argument("--json", action="store_true", help="Emit {text, report} JSON")
    ap.add_argument("--lang", choices=["auto", "en", "id", "any"], default="auto", help="Document language")
    ap.add_argument("--no-lexical", action="store_true", help="Skip lexical replacements")
    ap.add_argument("--lexicon", default=DEFAULT_LEX, help="Path to slop.json")
    args = ap.parse_args()

    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    lex = load_lexicon(args.lexicon)
    cleaned, report = deslop(raw, lex, lang=args.lang, run_lexical=not args.no_lexical)

    if args.json:
        print(json.dumps({"text": cleaned, "report": report}, indent=2, ensure_ascii=False))
        return

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(cleaned)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(cleaned)

    if args.report:
        render_report(report)


if __name__ == "__main__":
    main()
