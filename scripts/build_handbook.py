"""Build a single styled HTML handbook from the Markdown documentation.

The HTML is then printed to PDF with: playwright-cli pdf --filename=AgentCrash_Handbook.pdf
"""

import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "handbook.html"

SECTIONS = [
    ("Debug YOUR agent (the only guide you need)", "DEBUG_YOUR_AGENT.md"),
    ("5-8 Minute Showcase Run of Show", "SHOWCASE_5_8_MIN.md"),
    ("Live Demo Video Script", "LIVE_DEMO_SCRIPT.md"),
    ("Builder's Playbook", "BUILDERS_PLAYBOOK.md"),
    ("Quick Cheatsheet", "CHEATSHEET.md"),
    ("Complete Beginner to Expert Guide", "MASTER_GUIDE.md"),
    ("Demo with Agents Written in VS Code", "VSCODE_DEMO.md"),
    ("Connecting Foreign Agents (Rust, Go, any language)", "FOREIGN_AGENTS.md"),
    ("Integration Guide", "INTEGRATIONS.md"),
    ("Judge Demo Script", "DEMO_SCRIPT.md"),
    ("Project Reference (README)", "README.md"),
]

CSS = """
@page { size: A4; margin: 17mm 15mm 18mm 15mm; }
* { box-sizing: border-box; }
body {
  font-family: "Segoe UI", Inter, Arial, sans-serif;
  font-size: 9.6pt; line-height: 1.5; color: #1e293b;
  margin: 0; padding: 0;
}
.cover { text-align: center; padding-top: 105mm; page-break-after: always; }
.cover .brand { font-size: 13pt; letter-spacing: .35em; color: #0891b2; font-weight: 700; }
.cover h1 { font-size: 31pt; margin: 14px 0 6px; color: #0f172a; border: 0; }
.cover .tagline { font-size: 14pt; color: #0e7490; margin-bottom: 28px; }
.cover .meta { font-size: 10pt; color: #475569; line-height: 1.9; }
.cover .features { margin: 34px auto 0; max-width: 130mm; text-align: left; font-size: 9.5pt;
  border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px 22px; background: #f8fafc; }
.cover .features li { margin: 4px 0; }
.toc { page-break-after: always; }
.toc h1 { border: 0; }
.toc ol { font-size: 10.5pt; line-height: 2; }
.toc li { margin: 4px 0; }
.doc { page-break-before: always; }
.doc > h1:first-child { font-size: 21pt; color: #0e7490; border-bottom: 3px solid #22d3ee;
  padding-bottom: 8px; margin-top: 0; }
h1 { font-size: 17pt; color: #0e7490; border-bottom: 2px solid #bae6fd; padding-bottom: 5px; }
h2 { font-size: 13.5pt; color: #075985; margin-top: 20px; page-break-after: avoid; }
h3 { font-size: 11pt; color: #334155; margin-top: 16px; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
ul, ol { padding-left: 22px; }
li { margin: 3px 0; }
strong { color: #0f172a; }
a { color: #0891b2; text-decoration: none; }
code { font-family: Consolas, "Courier New", monospace; font-size: 8.6pt;
  background: #eef2f7; border: 1px solid #dbe3ec; border-radius: 3px; padding: 1px 3px; }
pre { background: #0d1424; color: #dbeafe; border-radius: 7px; padding: 10px 12px;
  font-size: 8.2pt; line-height: 1.45; white-space: pre-wrap; word-wrap: break-word;
  page-break-inside: avoid; border: 1px solid #1e293b; }
pre code { background: transparent; border: 0; padding: 0; color: inherit; font-size: inherit; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 14px;
  font-size: 8.4pt; page-break-inside: avoid; }
th, td { border: 1px solid #cbd5e1; padding: 5px 7px; vertical-align: top; text-align: left; }
th { background: #e0f2fe; color: #075985; font-weight: 700; }
tr:nth-child(even) td { background: #f8fafc; }
blockquote { border-left: 4px solid #22d3ee; margin: 10px 0; padding: 6px 12px;
  background: #f0f9ff; color: #0c4a6e; }
img { max-width: 100%; border: 1px solid #cbd5e1; border-radius: 6px; margin: 10px 0; }
hr { border: 0; border-top: 1px solid #cbd5e1; margin: 20px 0; }
.footer-note { margin-top: 30px; padding: 12px; border: 1px solid #cbd5e1;
  background: #f8fafc; border-radius: 6px; font-size: 8.6pt; color: #475569; }
"""

COVER = """
<div class="cover">
  <div class="brand">AGENTCRASH</div>
  <h1>The Complete Handbook</h1>
  <div class="tagline">Debug AI agents like you debug software.</div>
  <div class="meta">
    Version 3.0.0 · Open source · Local-first · $0 cost<br>
    Quick cheatsheet · Complete guide · Integrations · Demo script · Project reference<br>
    Prepared for hackathon demonstration and real-world use
  </div>
  <div class="features">
    <b>What is inside</b>
    <ul>
      <li>Beginner explanation of AI agents and why they are hard to debug</li>
      <li>Three real sample agents with different bug classes</li>
      <li>GDB-style debugging: breakpoints, step-over, watch variables, live data patching</li>
      <li>Deterministic root cause (contracts C1–C5), evidence chain and causal graph</li>
      <li>Safe checkpoint replay with idempotency gate, loop detection and kill switch</li>
      <li>Three ways to connect your own agent, plus troubleshooting and judge Q&A</li>
    </ul>
  </div>
</div>
"""

TOC = """
<div class="toc">
  <h1>Table of contents</h1>
  <ol>
    <li>Debug YOUR agent — the only guide you need: connect your agent, breakpoints, replay</li>
    <li>5-8 Minute Showcase — the exact timed run of show with words, clicks and recovery table</li>
    <li>Live Demo Video Script — scene-by-scene walkthrough with real screenshots and outputs</li>
    <li>Builder's Playbook — plain-language complete guide to building agents, integrating and demoing</li>
    <li>Quick Cheatsheet — one-page command and workflow reference</li>
    <li>Complete Beginner to Expert Guide — 18 sections, from "what is an agent" to the pre-hackathon checklist</li>
    <li>Demo with Agents Written in VS Code — credibility demo with your own code</li>
    <li>Connecting Foreign Agents — Rust, Go, Java and any framework via 3 HTTP calls</li>
    <li>Integration Guide — in-process SDK, remote client and language-agnostic HTTP ingest</li>
    <li>Judge Demo Script — 3-minute narration, backup scenarios and Q&A</li>
    <li>Project Reference — architecture, API, repository layout and open-source notes</li>
  </ol>
  <div class="footer-note">
    <b>How to use this handbook:</b> keep the cheatsheet beside you during the demo.
    Read the complete guide the night before. Use the integration guide when connecting a real agent.
    Use the demo script while presenting.
  </div>
</div>
"""


def convert(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    # README image paths are written relative to the repo root; fix for docs/handbook.html
    text = text.replace("docs/screenshots/", "screenshots/")
    return markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"],
    )


def main():
    parts = [COVER, TOC]
    for title, filename in SECTIONS:
        source = ROOT / filename if filename == "README.md" else DOCS / filename
        parts.append(f'<section class="doc"><h1>{title}</h1>{convert(source)}</section>')

    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Handbook</title>"
        f"<style>{CSS}</style></head><body>{''.join(parts)}</body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
