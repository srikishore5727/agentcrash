"""Build the screenshot guide PDF for connecting the user's own agent."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "myagent_guide.html"

COVER = """
<div class="cover">
  <div class="brand">YOUR AGENT + AGENTCRASH</div>
  <h1>Step by Step</h1>
  <div class="tagline">Connect your own agent.py — with real screenshots</div>
  <div class="meta">
    demo_agents/blog_update/agent.py stays unchanged<br>
    One wrapper · full trace · breakpoints · evidence · replay
  </div>
  <div class="features">
    <b>Inside</b>
    <ol>
      <li>Start AgentCrash and run your agent</li>
      <li>Read the full timeline, including a hidden feed failure</li>
      <li>Inspect autopsy evidence and causal graph</li>
      <li>Set a breakpoint, pause, continue, step over, patch data</li>
      <li>Replay safely and explain it to judges</li>
    </ol>
  </div>
</div>
"""


def main():
    text = (DOCS / "MY_AGENT_GUIDE_PDF.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Connect My Agent</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
