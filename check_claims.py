"""M9 Claim checker: fail if any number in the deck does not come from results/metrics.json.

    python check_claims.py path/to/deck.tex      # check the LaTeX source
    python check_claims.py path/to/deck.pdf      # check the compiled PDF (needs pdftotext);
                                                 # only $, %, million/billion numbers, since charts add tick labels

Rules
1. Every \\M{name} macro must name a metric that exists and has a value.
2. Every other number in the slide text must equal the display string of some metric,
   or be an allowed literal (years, slide numbers, k, small counts in ALLOW).
Exit code 1 on any failure, so it can gate the final submission.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METRICS = ROOT / "results" / "metrics.json"
# Literals that are not claims: years, SDG labels, slide furniture. Extend with care.
ALLOW = {str(y) for y in range(1800, 2036)} | {"4", "4.1", "12", "2", "3", "1", "10", "0", "100", "90",
                                          "80%",   # forecast interval level, a method parameter
                                          "625",   # HCI test-score benchmark (Kraay 2018), a definition
                                          "8%", "10.1%",  # cited return per school year and its literature-average sensitivity
                                          "15", "20", "30",  # chart sizes and rank tiers: definitions, not claims
                                          "$30", "$300", "$1,000"}  # log-axis tick labels on the M10 chart
NUM = re.compile(r"(?<![\w.])\$?\d(?:[\d,]*\d)?(?:\.\d+)?%?(?:\s(?:million|billion|trillion))?")


def strip_tex(src: str) -> str:
    src = re.sub(r"(?<!\\)%.*", "", src)                                   # comments
    src = re.sub(r"(?<!\\)\$[^$]*\$", " ", src)                               # inline math: formulas, not claims
    src = re.sub(r"![0-9]+!?", " ", src)                                    # xcolor mixes such as white!70!accent
    src = re.sub(r"\\fontsize\{[^}]*\}\{[^}]*\}", " ", src)                 # font sizes
    src = re.sub(r"\\(cite[pt]?|label|ref|bibliography\w*)\{[^}]*\}", " ", src)
    src = re.sub(r"\\begin\{(note|comment)\}.*?\\end\{\1\}", "", src, flags=re.S)
    src = re.sub(r"\\note\{[^}]*\}", "", src)
    src = re.sub(r"\\(includegraphics|input|usepackage|documentclass|definecolor|setbeamer\w*|usetheme|"
                 r"geometry|hspace|vspace|setlength|column|begin\{columns\}|url|href)(\[[^\]]*\])?\{[^}]*\}", " ", src)
    src = re.sub(r"\[[^\]]*(width|height|scale)[^\]]*\]", " ", src)
    src = re.sub(r"\{[\d.]+\\(textwidth|linewidth|paperwidth)\}", " ", src)
    src = re.sub(r"\d+(\.\d+)?\s?(pt|cm|mm|em|ex)\b", " ", src)
    src = re.sub(r"\{[\d.]+\}\{[\d.]+\}\{[\d.]+\}", " ", src)              # RGB triples
    return src


def main(path: Path) -> int:
    metrics = {m["name"]: m for m in json.loads(METRICS.read_text())}
    displays = {m["display"] for m in metrics.values() if m["display"]}
    displays |= {d.replace("$", "") for d in displays}
    errors = []

    pdf = path.suffix == ".pdf"
    if pdf:
        # PDF text includes chart axis ticks, so only unit-bearing numbers ($, %, million...) are checked.
        # The .tex check is the strict gate; run both.
        text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True).stdout
        if "??" in text:
            errors.append("PDF contains '??': an undefined \\M{} metric was rendered")
    else:
        raw = path.read_text()
        if "\\begin{document}" in raw:  # the preamble holds styling, not claims
            raw = raw.split("\\begin{document}", 1)[1]
        raw = re.sub(r"(?<!\\)%.*", "", raw)
        for name in re.findall(r"\\M\{([^}]*)\}", raw):
            if name not in metrics:
                errors.append(f"\\M{{{name}}}: no such metric")
            elif metrics[name]["value"] is None:
                errors.append(f"\\M{{{name}}}: metric has no value")
        text = re.sub(r"\\M\{[^}]*\}", " ", strip_tex(raw))

    text = text.replace("\\%", "%").replace("\\$", "$")
    for line_no, line in enumerate(text.splitlines(), 1):
        for tok in NUM.findall(line):
            t = tok.strip()
            bare = t.lstrip("$").rstrip("%")
            if pdf and not re.search(r"[$%]|illion", t):
                continue
            if pdf and any(f"{t} {u}" in displays for u in ("million", "billion", "trillion")):
                continue  # PDF layout split the number from its unit across lines
            if t in ALLOW or bare in ALLOW or t in displays or t.lstrip("$") in displays:
                continue
            errors.append(f"line {line_no}: '{t}' is not in metrics.json -> {line.strip()[:90]}")

    if errors:
        print(f"CLAIM CHECK FAILED: {len(errors)} problem(s)")
        print("\n".join(errors))
        return 1
    print(f"Claim check passed: every number in {path.name} traces to results/metrics.json")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1])))
