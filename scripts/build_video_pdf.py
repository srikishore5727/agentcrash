"""Build the final screenshot video-recording guide PDF."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "video_guide_final.html"

COVER = """
<div class="cover">
  <div class="brand">FINAL DEMO VIDEO</div>
  <h1>Recording Guide</h1>
  <div class="tagline">Verified features · real screenshots · exact words</div>
  <div class="meta">
    One agent · all features · 2 to 3 minutes<br>
    github.com/srikishore5727/agentcrash
  </div>
  <div class="features">
    <b>Inside</b>
    <ol>
      <li>Verification report — every feature tested</li>
      <li>Before you record — clean setup</li>
      <li>10 scenes — from opening line to closing line</li>
      <li>9 real screenshots</li>
      <li>Judge Q&A, troubleshooting, final checklist</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "VIDEO_GUIDE_FINAL.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Final Video Guide</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
