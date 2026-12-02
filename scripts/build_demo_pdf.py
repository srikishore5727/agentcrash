"""Build a standalone, print-ready HTML for the live demo walkthrough.

Print it with: playwright-cli pdf --filename=AgentCrash_LIVE_DEMO.pdf
"""

from pathlib import Path

import markdown

from build_handbook import CSS  # reuse the handbook print styles

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "live_demo.html"

COVER = """
<div class="cover">
  <div class="brand">AGENTCRASH</div>
  <h1>Live Demo Walkthrough</h1>
  <div class="tagline">Scene-by-scene guide. Say it. Click it. Show it.</div>
  <div class="meta">
    Version 3.0.0 · 16 scenes · real screenshots · real terminal outputs<br>
    Follow this during the meeting. Keep it open beside the dashboard.
  </div>
  <div class="features">
    <b>The 16 scenes</b>
    <ol>
      <li>Open with the problem</li>
      <li>Run the broken agent</li>
      <li>Dashboard overview</li>
      <li>Failed timeline</li>
      <li>Autopsy + evidence chain</li>
      <li>Causal graph</li>
      <li>Replay + approval</li>
      <li>Breakpoint + live data patch</li>
      <li>Kill switch</li>
      <li>Clean agent — no false alarms</li>
      <li>Agent 2 — silent loop waste</li>
      <li>Agent 2 clean</li>
      <li>Where to add code in any agent</li>
      <li>Why the world needs this</li>
      <li>Security and honesty</li>
      <li>Closing line + judge Q&A</li>
    </ol>
  </div>
</div>
"""

EXTRA_CSS = """
.doc > h1:first-child { font-size: 20pt; }
.scene-label { color:#0e7490; font-weight:700; font-size:10pt; text-transform:uppercase;
  letter-spacing:.12em; margin-top:18px; page-break-after:avoid; }
"""


def main():
    text = (DOCS / "LIVE_DEMO_SCRIPT.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Live Demo</title>"
        f"<style>{CSS}\n{EXTRA_CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
