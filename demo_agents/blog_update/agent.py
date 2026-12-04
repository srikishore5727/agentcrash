"""
Daily Technical Reading Agent
-----------------------------
No Gemini API key, no paid API, and no extra Python packages required.

Run:
    python agent.py

The agent reads public engineering RSS feeds, picks one recent technical article,
uses the publisher's RSS excerpt to create a clear reading brief, and writes
daily_tech_read.html in the same folder.
"""

import html
import re
import sys
import webbrowser
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


FEEDS = [
    ("Cloudflare Blog", "https://blog.cloudflare.com/rss/"),
    ("GitHub Blog", "https://github.blog/feed/"),
    ("Netflix TechBlog", "https://netflixtechblog.com/feed"),
    ("AWS Architecture Blog", "https://aws.amazon.com/blogs/architecture/feed/"),
    ("Meta Engineering", "https://engineering.fb.com/feed/"),
    ("Stripe Blog", "https://stripe.com/blog/feed.rss"),
    ("Uber Engineering", "https://www.uber.com/blog/engineering/rss/"),
]

KEYWORDS = (
    "engineering", "developer", "software", "database", "security",
    "performance", "distributed", "cloud", "kubernetes", "linux",
    "network", "system", "infrastructure", "architecture", "ai",
    "machine learning", "open source", "api", "backend", "frontend",
)


def clean_text(value):
    """Remove HTML tags and normalize whitespace."""
    if not value:
        return ""
    value = re.sub(r"<(script|style).*?</\\1>", " ", value, flags=re.I | re.S)
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    return re.sub(r"\\s+", " ", value).strip()


def get_text(element, names):
    for name in names:
        node = element.find(name)
        if node is not None and node.text:
            return node.text.strip()
    # RSS content:encoded may use a namespace
    for node in element.iter():
        if node.tag.endswith("}encoded") and node.text:
            return node.text.strip()
    return ""


def parse_date(value):
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return None


def fetch_feed(source_name, feed_url):
    request = Request(
        feed_url,
        headers={"User-Agent": "DailyTechnicalReadingAgent/1.0 (personal demo)"},
    )
    with urlopen(request, timeout=12) as response:
        raw = response.read(2_500_000)

    root = ET.fromstring(raw)
    entries = [
        node for node in root.iter()
        if node.tag.split("}")[-1].lower() in ("item", "entry")
    ]

    articles = []
    for entry in entries:
        title = clean_text(get_text(entry, ["title"]))
        link = get_text(entry, ["link"])
        if not link:
            for node in entry:
                if node.tag.endswith("}link") or node.tag == "link":
                    link = node.attrib.get("href", "") or (node.text or "")
                    if link:
                        break
        summary = clean_text(
            get_text(entry, ["description", "summary", "content"])
        )
        date_value = get_text(entry, ["pubDate", "published", "updated"])
        published = parse_date(date_value)

        if title and link.startswith("http"):
            articles.append({
                "source": source_name,
                "title": title,
                "url": link,
                "summary": summary,
                "published": published,
            })
    return articles


def choose_article(articles):
    """Pick a relevant, fresh article — but a DIFFERENT one every run."""
    import random

    now = datetime.now(timezone.utc)
    state_file = Path(__file__).resolve().parent / ".last_article"
    last_url = state_file.read_text(encoding="utf-8").strip() if state_file.exists() else ""

    def score(article):
        text = (article["title"] + " " + article["summary"]).lower()
        keyword_score = sum(1 for word in KEYWORDS if word in text)
        published = article["published"]
        if published:
            age_hours = max(0, (now - published.astimezone(timezone.utc)).total_seconds() / 3600)
            freshness = max(0, 72 - age_hours) / 72
        else:
            freshness = 0
        # Small random jitter breaks ties and varies the pick between runs.
        return keyword_score + freshness + random.random() * 2

    # Prefer a different article than the one we used last time.
    pool = [a for a in articles if a["url"] != last_url] or articles
    chosen = max(pool, key=score)
    state_file.write_text(chosen["url"], encoding="utf-8")
    return chosen


def make_reading_brief(article):
    excerpt = article["summary"]
    if not excerpt:
        excerpt = (
            "The publisher did not include a readable summary in its RSS feed. "
            "Open the original article to explore the implementation and details."
        )

    # Keep the explanation honest: this is based on the publisher's feed excerpt,
    # not a claim that an AI model read the full article.
    short = excerpt[:850].strip()
    if len(excerpt) > 850:
        short += "…"

    return {
        "what": short,
        "why": (
            "This is worth reading because it comes from an engineering team's "
            "own publication and discusses a practical technology or engineering topic."
        ),
        "learn": (
            "While reading, look for the problem the team faced, the approach they chose, "
            "the trade-offs they mention, and what you could reuse in your own projects."
        ),
    }


def build_html(article, brief):
    title = html.escape(article["title"])
    source = html.escape(article["source"])
    url = html.escape(article["url"], quote=True)
    what = html.escape(brief["what"])
    why = html.escape(brief["why"])
    learn = html.escape(brief["learn"])
    today = datetime.now().strftime("%A, %d %B %Y")
    published = article["published"].strftime("%d %b %Y") if article["published"] else "Date not supplied"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Daily Technical Reading</title>
<style>
:root {{ color-scheme: dark; --bg:#0b1020; --panel:#141c31; --muted:#9aa8c7; --text:#edf2ff; --accent:#8b9cff; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; min-height:100vh; background:radial-gradient(circle at 15% 0%,#24335e 0,transparent 38%),var(--bg); color:var(--text); font:16px/1.65 Inter,Segoe UI,Arial,sans-serif; }}
main {{ width:min(900px,92%); margin:0 auto; padding:54px 0 70px; }}
.eyebrow {{ color:#aab7ff; font-size:13px; font-weight:700; letter-spacing:2px; text-transform:uppercase; }}
h1 {{ font-size:clamp(34px,6vw,58px); line-height:1.08; margin:12px 0; letter-spacing:-1.8px; }}
.sub {{ color:var(--muted); margin-bottom:32px; }}
.card {{ background:rgba(20,28,49,.92); border:1px solid #293653; border-radius:22px; padding:28px; margin:18px 0; box-shadow:0 18px 60px #0003; }}
.tag {{ display:inline-block; color:#c4ccff; background:#28345d; border-radius:99px; padding:5px 12px; font-size:12px; font-weight:700; }}
h2 {{ margin:14px 0 8px; font-size:25px; line-height:1.25; }}
h3 {{ margin:0 0 8px; font-size:17px; color:#c7d0ff; }}
p {{ color:#d7def0; margin:0; }}
.meta {{ color:var(--muted); font-size:13px; margin:12px 0 20px; }}
.button {{ display:inline-block; background:#8797ff; color:#10162b; text-decoration:none; padding:12px 18px; border-radius:12px; font-weight:800; margin-top:22px; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
.note {{ color:var(--muted); font-size:13px; margin-top:26px; }}
@media(max-width:650px) {{ main{{padding-top:32px}} .grid{{grid-template-columns:1fr}} .card{{padding:21px}} }}
</style>
</head>
<body><main>
<div class="eyebrow">Your daily engineering read</div>
<h1>One idea.<br>Better engineering.</h1>
<div class="sub">{html.escape(today)} · A fresh article selected from engineering publications</div>

<section class="card">
<span class="tag">{source}</span>
<h2>{title}</h2>
<div class="meta">Published: {html.escape(published)}</div>
<p>{what}</p>
<a class="button" href="{url}" target="_blank" rel="noopener noreferrer">Read the original article ↗</a>
</section>

<div class="grid">
<section class="card"><h3>Why this matters</h3><p>{why}</p></section>
<section class="card"><h3>What to look for</h3><p>{learn}</p></section>
</div>
<p class="note">Demo note: this no-API version uses the article description supplied by its publisher's RSS feed. It does not claim to have read or summarized the full article. Run the script again to discover another current article.</p>
</main></body></html>"""


def main():
    print("\\n🤖 Daily Technical Reading Agent")
    print("=" * 38)
    print("🔎 Checking engineering blog feeds...")

    all_articles = []
    for source, feed_url in FEEDS:
        try:
            found = fetch_feed(source, feed_url)
            all_articles.extend(found)
            print(f"  ✓ {source}: {len(found)} article(s)")
        except (HTTPError, URLError, TimeoutError, ET.ParseError, OSError) as error:
            print(f"  - {source}: unavailable ({error})")
        except Exception as error:
            print(f"  - {source}: skipped ({error})")

    if not all_articles:
        print("\\nCould not load any RSS feeds.")
        print("Check your internet connection and try again.")
        input("\\nPress Enter to exit...")
        return

    article = choose_article(all_articles)
    brief = make_reading_brief(article)
    page = build_html(article, brief)

    output = Path(__file__).resolve().parent / "daily_tech_read.html"
    output.write_text(page, encoding="utf-8")

    print("\\n🧠 Selected one article.")
    print(f"📖 {article['title']}")
    print(f"🌐 Source: {article['source']}")
    print(f"\\n✅ Created: {output}")
    print("🌍 Opening your reading page...")
    webbrowser.open(output.as_uri())


if __name__ == "__main__":
    main()
