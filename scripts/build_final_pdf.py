"""Build the final all-in-one showcase guide PDF."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "final_guide.html"

COVER = """
<div class="cover">
  <div class="brand">HACKATHON SHOWCASE</div>
  <h1>AgentCrash</h1>
  <div class="tagline">Final Guide — from zero to demo</div>
  <div class="meta">
    Start here. Follow it in order. Everything you need is inside.<br>
    github.com/srikishore5727/agentcrash
  </div>
  <div class="features">
    <b>You will learn</b>
    <ol>
      <li>What an AI agent is and why it is hard to debug</li>
      <li>How to run the two demo agents (broken and clean)</li>
      <li>How to find the real cause with evidence</li>
      <li>How to pause, patch data, continue and step over</li>
      <li>How any friend can connect their own agent</li>
      <li>Exactly what to say to judges</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "FINAL_SHOWCASE_GUIDE.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Final Guide</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
