#!/usr/bin/env python3
"""
detect.py - a six-check panel that scores how AI-generated or poorly formatted a Google Doc looks.

What this is:  six local heuristics computed on your machine from the document text alone.
Nothing is uploaded anywhere. Checks cover Google Docs heading hygiene, Markdown-to-Docs
formatting leaks, typographic/invisible fingerprints, stock slop density, sentence-length
burstiness, and structural voice signals. Works across languages (built-in English and
Indonesian lexicons; universal checks work on any language).

What this is NOT:  GPTZero, Originality, Copyleaks, Winston, or Turnitin. It does not call
external APIs and cannot guarantee external detector verdicts. Never claim a doc is
"undetectable".

Each check returns a HUMAN/CRAFT score from 0 to 100. Higher is cleaner.

Usage:
  python detect.py draft.md
  python detect.py before.md after.md
  python detect.py draft.md --json
  cat draft.md | python detect.py - --lang id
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
sys.path.insert(0, HERE)
import deslop as _deslop  # noqa: E402

WORD_RE = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", re.UNICODE)
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
SENT_RE = re.compile(r"[^.!?\u3002\uff01\uff1f\n]+[.!?\u3002\uff01\uff1f]*")
NUM_DATE_RE = re.compile(r"\b\d[\d,./:-]*%?\b|\$\d")
URL_MARKER_RE = re.compile(r"https?://\S+")

CHECKS = [
    "HEADING HYGIENE",
    "DOC FORMATTING",
    "FINGERPRINT",
    "SLOP DENSITY",
    "BURSTINESS",
    "VOICE & STRUCTURE",
]


def clamp(n):
    return max(0.0, min(100.0, n))


def scale(value, human, machine):
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100.0)


def extract_words(text):
    w = WORD_RE.findall(text)
    if len(w) < 10:
        cjk = CJK_CHAR_RE.findall(text)
        if len(cjk) > len(w):
            # Approximate word tokens for unspaced CJK text (~2 chars/word)
            return ["".join(cjk[i:i + 2]) for i in range(0, len(cjk), 2)]
    return w


def strip_code_and_tables(text):
    cleaned = _deslop.CODE_FENCE_RE.sub("", text)
    lines = []
    for ln in cleaned.splitlines():
        if _deslop.HEADING_RE.match(ln):
            continue
        if _deslop.IMAGE_LINE_RE.match(ln):
            continue
        if re.match(r"^\s*\|.*\|\s*$", ln):
            continue
        if re.match(r"^\s*(?:---+|___+|\*\*\*+)\s*$", ln):
            continue
        lines.append(ln)
    return "\n".join(lines)


def check_headings(text, lex):
    findings = _deslop.analyze_headings(text, lex)
    if not findings:
        headings = [ln for ln in text.splitlines() if _deslop.HEADING_RE.match(ln)]
        return 100.0, f"clean hierarchy ({len(headings)} heading(s), 0 issues)"

    weights = {"HIGH": 18, "MEDIUM": 12, "LOW": 7}
    penalty = 0
    labels = []
    for f in findings:
        w = weights.get(f.get("severity", "MEDIUM"), 12)
        penalty += w * min(f["count"], 3)
        labels.append(f"{f['id']} ({f['count']}x)")
    score = clamp(100.0 - penalty)
    return score, ", ".join(labels[:4]) + (", ..." if len(labels) > 4 else "")


def check_doc_formatting(text, lex):
    penalty = 0
    notes = []

    for leak in lex.get("doc_leaks", []):
        try:
            n = len(re.findall(leak["regex"], text))
        except re.error:
            continue
        if n:
            penalty += 15 * min(n, 3)
            notes.append(f"{leak['id']} ({n}x)")

    clean_no_code = _deslop.CODE_FENCE_RE.sub("", text)
    hr_count = len(re.findall(r"(?m)^\s*(?:---+|___+|\*\*\*+)\s*$", clean_no_code))
    if hr_count >= 1:
        penalty += 15 * min(hr_count, 3)
        notes.append(f"horizontal-rule ({hr_count}x)")

    cap_weights = {
        "uncaptioned-table": 16,
        "uncaptioned-figure": 16,
        "table-missing-narration": 10,
        "figure-missing-narration": 10,
        "table-caption-not-h5": 8,
        "figure-caption-not-h6": 8,
    }
    for f in _deslop.analyze_tables_and_figures(text):
        penalty += cap_weights.get(f["id"], 10) * min(f["count"], 3)
        notes.append(f"{f['id']} ({f['count']}x)")

    # Mechanical boldface overuse outside headings/tables
    prose = strip_code_and_tables(text)
    words = extract_words(prose)
    bold_spans = re.findall(r"\*\*([^*\n]+)\*\*", prose)
    bold_words = sum(len(extract_words(b)) for b in bold_spans)
    if len(words) >= 40 and (bold_words / max(len(words), 1)) > 0.12:
        penalty += 14
        notes.append(f"bold-overuse ({bold_words}/{len(words)} words)")

    score = clamp(100.0 - penalty)
    if not notes:
        return 100.0, "no horizontal rules, leaks, or uncaptioned tables/figures"
    return score, ", ".join(notes[:4]) + (", ..." if len(notes) > 4 else "")


def check_fingerprint(text):
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("—")
    spaced_dd = len(re.findall(r"\s--\s", text))
    weird_spaces = sum(text.count(c) for c in "\u00a0\u202f\u2009\u2007\u2003\u2002")

    words = extract_words(text)
    quote_pairs = len(re.findall(r'["“][^"\n”]{1,40}["”]', text))
    scare_excess = max(0.0, quote_pairs - max(2.0, len(words) / 80.0))

    raw_hits = invisible * 5 + em * 3 + spaced_dd * 2 + weird_spaces + scare_excess * 2
    per1k = raw_hits * 1000.0 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=10.0)
    detail = (
        f"{invisible} invisible, {em} em dash, {spaced_dd} '--', "
        f"{weird_spaces} hard space, {quote_pairs} quoted phrase(s)"
    )
    return score, detail


def check_slop(text, lex, lang):
    w = extract_words(text)
    if not w:
        return 50.0, "empty"

    hits = 0
    found = []
    bucket = lex.get("lexicons", {}).get(lang)
    if bucket:
        for entry in bucket.get("phrases", []) + bucket.get("words", []):
            pattern = re.compile(r"\b" + re.escape(entry["find"]).replace(r"\ ", r"\s+") + r"\b", re.IGNORECASE)
            n = len(pattern.findall(text))
            if n:
                hits += n
                found.append(entry["find"])
        density = hits * 100.0 / len(w)
        score = scale(density, human=0.0, machine=3.5)
        detail = f"[{lang}] {hits} stock term(s), {density:.1f}/100 words"
        if found:
            detail += " (" + ", ".join(sorted(set(found))[:4]) + (", ..." if len(set(found)) > 4 else "") + ")"
        return score, detail

    # Any other language: run universal/cross-lingual chatbot & model-disclaimer checks
    universal_patterns = [
        r"(?i)\bas an ai\b",
        r"(?i)\bas a language model\b",
        r"(?i)\bi hope this helps\b",
        r"(?i)\blet me know if you have any questions\b",
    ]
    for pat in universal_patterns:
        n = len(re.findall(pat, text))
        if n:
            hits += n
    score = clamp(92.0 - hits * 25.0)
    return score, f"[universal/{lang}] {hits} universal tell(s); no {lang} lexicon yet (audit prose manually)"


def check_burstiness(text):
    prose = strip_code_and_tables(text)
    # Remove bullet prefixes for sentence splitting
    prose = re.sub(r"(?m)^\s*[-*•]\s+", "", prose)
    prose = re.sub(r"(?m)^\s*\d+[.)]\s+", "", prose)

    sents = []
    for s in SENT_RE.findall(prose):
        toks = extract_words(s)
        if len(toks) > 2:
            sents.append(len(toks))

    if len(sents) < 4:
        return 65.0, f"only {len(sents)} prose sentence(s) (need 4+ to measure variation)"

    mean = statistics.mean(sents)
    cv = statistics.pstdev(sents) / mean if mean else 0.0
    score = scale(cv, human=0.65, machine=0.18)
    return score, f"variation {cv:.2f} across {len(sents)} sentences (want 0.45+)"


def check_voice_structure(text, lex):
    prose = strip_code_and_tables(text)
    w = extract_words(prose)
    if len(w) < 20:
        return 65.0, "too short to judge structure"

    tells = 0
    names = []
    for s in lex.get("structures", []):
        try:
            n = len(re.findall(s["regex"], text, re.MULTILINE))
        except re.error:
            continue
        if n:
            tells += n
            names.append(s["id"])

    # Bullets-for-argument check: too many bullet lines relative to prose lines
    non_empty = [ln for ln in prose.splitlines() if ln.strip()]
    bullet_lines = [ln for ln in non_empty if re.match(r"^\s*(?:[-*•]|\d+[.)])\s+\S", ln)]
    bullet_ratio = len(bullet_lines) / max(len(non_empty), 1)
    bullet_lens = [len(extract_words(b)) for b in bullet_lines]
    uniform_bullets = len(bullet_lens) >= 4 and statistics.pstdev(bullet_lens) < 1.5

    # Concrete specificity (language-agnostic: numbers, dates, URLs)
    markers = len(NUM_DATE_RE.findall(text)) + len(URL_MARKER_RE.findall(text))
    marker_density = markers * 100.0 / max(len(w), 1)

    score = 100.0 - tells * 18.0
    if bullet_ratio > 0.65 and len(non_empty) >= 6:
        score -= 18.0
        names.append(f"bullet-heavy ({bullet_ratio:.0%})")
    if uniform_bullets:
        score -= 10.0
        names.append("uniform-bullets")
    if marker_density < 0.8 and len(w) >= 60:
        score -= 12.0
        names.append("low-concrete-markers")

    score = clamp(score)
    detail = f"{tells} structural tell(s), {markers} concrete marker(s), {bullet_ratio:.0%} bullet lines"
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return score, detail


def run(text, lex, lang="auto"):
    resolved_lang = _deslop.detect_language(text) if lang == "auto" else lang
    results = {
        "HEADING HYGIENE": check_headings(text, lex),
        "DOC FORMATTING": check_doc_formatting(text, lex),
        "FINGERPRINT": check_fingerprint(text),
        "SLOP DENSITY": check_slop(text, lex, resolved_lang),
        "BURSTINESS": check_burstiness(text),
        "VOICE & STRUCTURE": check_voice_structure(text, lex),
    }
    scores = [results[c][0] for c in CHECKS]
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = "PASS" if overall >= 70.0 and min(scores) >= 55.0 else (
        "REVIEW" if overall >= 50.0 else "FLAGGED"
    )
    return results, overall, verdict, resolved_lang


def bar(score, width=22):
    filled = round(score / 100.0 * width)
    return "#" * filled + "." * (width - filled)


def render(results, overall, verdict, lang, label=None, out=sys.stdout):
    title = "GDOCS ANTI-SLOP PANEL" + (f"  -  {label}" if label else "") + f"  [{lang}]"
    print("\n" + title, file=out)
    print("=" * max(len(title), 66), file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<18} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<18} {detail}", file=out)
    print("-" * 66, file=out)
    print(f"  {'CRAFT SCORE':<18} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "PASS":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Weakest signal: {weakest}. Fix that first.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Score how AI-generated or sloppy a Google Doc draft looks.")
    ap.add_argument("input", nargs="?", default="-", help="Markdown/text file, or - for stdin")
    ap.add_argument("compare", nargs="?", help="Optional second file for before/after comparison")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    ap.add_argument("--lang", choices=["auto", "en", "id", "any"], default="auto", help="Document language")
    ap.add_argument("--lexicon", default=DEFAULT_LEX, help="Path to slop.json")
    args = ap.parse_args()

    lex = _deslop.load_lexicon(args.lexicon)
    read = lambda p: sys.stdin.read() if p == "-" else open(p, encoding="utf-8").read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    rendered = []
    for name, text in targets:
        results, overall, verdict, resolved_lang = run(text, lex, lang=args.lang)
        rendered.append((name, results, overall, verdict, resolved_lang))
        payload.append({
            "source": name,
            "language": resolved_lang,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "human_score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2, ensure_ascii=False))
        sys.exit(0 if payload[-1]["verdict"] == "PASS" else 1)

    for name, results, overall, verdict, resolved_lang in rendered:
        lbl = os.path.basename(name) if args.compare else None
        render(results, overall, verdict, resolved_lang, label=lbl)

    if args.compare:
        a, b = payload
        delta = b["human_score"] - a["human_score"]
        print(
            f"  {a['human_score']:.1f} {a['verdict']}  ->  "
            f"{b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n"
        )

    sys.exit(0 if payload[-1]["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
