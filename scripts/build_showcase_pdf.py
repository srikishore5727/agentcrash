"""Build a standalone, print-ready showcase PDF.

Print with: playwright-cli pdf --filename=AgentCrash_SHOWCASE.pdf
"""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "showcase.html"

COVER = """
<div class="cover">
  <div class="brand">AGENTCRASH</div>
  <h1>5-8 Minute Showcase</h1>
  <div class="tagline">Start here. Finish strong. Say exactly this.</div>
  <div class="meta">
    Version 3.0.0 · timed run of show · real screenshots · judge Q&A<br>
    Keep this open beside the dashboard during the demo
  </div>
  <div class="features">
    <b>The flow</b>
    <ol>
      <li>0:00 Problem story — no screen</li>
      <li>0:40 Dashboard + local positioning</li>
      <li>1:20 Agent 1 fails — timeline, evidence, causal graph</li>
      <li>2:40 Breakpoint + live data patch + replay</li>
      <li>3:40 Clean run — no false alarms</li>
      <li>4:40 Agent 2 loop + kill switch</li>
      <li>5:40 Integrate your own agent</li>
      <li>6:40 Architecture + why we stand out</li>
      <li>7:20 Closing line + questions</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "SHOWCASE_5_8_MIN.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Showcase</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
