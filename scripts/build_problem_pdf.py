"""Build the submission-ready Problem Statement PDF."""

from pathlib import Path

import markdown

from build_handbook import CSS

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT = DOCS / "problem_statement.html"

COVER = """
<div class="cover">
  <div class="brand">HACKATHON SUBMISSION</div>
  <h1>AgentCrash</h1>
  <div class="tagline">Problem Statement &amp; Proposed Solution</div>
  <div class="meta">
    Debug AI agents like you debug software<br>
    Local-first · Open source · Framework-agnostic · $0 cost<br>
    github.com/srikishore5727/agentcrash
  </div>
  <div class="features">
    <b>The ask</b>
    <p>AI agents fail after dozens of autonomous actions, but logs show only the final error.
    Teams need a debugger that finds the real cause, pauses a live agent, changes data,
    and replays the fix safely — for any agent, in any language.</p>
  </div>
</div>
"""


def main():
    text = (DOCS / "PROBLEM_STATEMENT.md").read_text(encoding="utf-8")
    body = markdown.markdown(
        text, extensions=["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
    )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>AgentCrash Problem Statement</title>"
        f"<style>{CSS}</style></head><body>"
        f"{COVER}<section class='doc'>{body}</section></body></html>"
    )
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
