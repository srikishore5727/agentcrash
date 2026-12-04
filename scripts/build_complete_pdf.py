"""Build the complete demo + live showcase guide PDF."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "complete_showcase.html"

COVER = """
<div class="cover">
  <div class="brand">AGENTCRASH</div>
  <h1>Complete Demo &amp;<br>Live Showcase Guide</h1>
  <div class="tagline">Debug AI agents like you debug software.</div>
  <div class="meta">
    Problem → Product → Why it is different → Full 13-scene demo<br>
    Two sample agents + your own blog agent · all features · 12 real screenshots<br>
    Simple English · Read top to bottom
  </div>
  <div class="features">
    <b>Inside</b>
    <ol>
      <li>The problem: agents fail late, mistakes happen early</li>
      <li>The product: GDB + flight recorder + recovery for agents</li>
      <li>Why it beats logging-only and tracing-only tools</li>
      <li>13 scenes: buggy, clean, and your own agent — with exact words</li>
      <li>Feature map, judge answers, troubleshooting, final checklist</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "COMPLETE_DEMO_SHOWCASE.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Complete Demo &amp; Live Showcase Guide</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
