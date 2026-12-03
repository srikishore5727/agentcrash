"""Build the demo-video recording guide PDF."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "recording_guide.html"

COVER = """
<div class="cover">
  <div class="brand">DEMO VIDEO</div>
  <h1>Recording Guide</h1>
  <div class="tagline">Follow it in order. Say the words. Show the clicks.</div>
  <div class="meta">
    Connect any agent · trace · breakpoint · patch · autopsy · replay · delete<br>
    github.com/srikishore5727/agentcrash
  </div>
  <div class="features">
    <b>12 scenes</b>
    <ol>
      <li>Problem statement (no screen)</li>
      <li>Connect a real multi-file agent in one command</li>
      <li>Trace every tool call, including hidden failures</li>
      <li>Buggy agent fails</li>
      <li>Autopsy: root cause + evidence</li>
      <li>Causal graph</li>
      <li>Breakpoint, continue, step over, patch data</li>
      <li>Replay with approval</li>
      <li>Clean agent, zero findings</li>
      <li>Delete traces</li>
      <li>Connect any other agent</li>
      <li>Closing line</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "RECORDING_GUIDE.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Recording Guide</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
