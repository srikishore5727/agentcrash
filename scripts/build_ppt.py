"""Build a clean, beginner-friendly hackathon PowerPoint for AgentCrash."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "AgentCrash_Hackathon_Presentation.pptx"
SHOTS = ROOT / "docs" / "screenshots"

BG = RGBColor(11, 16, 32)
PANEL = RGBColor(20, 28, 49)
PANEL2 = RGBColor(27, 37, 64)
CYAN = RGBColor(34, 211, 238)
BLUE = RGBColor(135, 151, 255)
TEXT = RGBColor(237, 242, 255)
MUTED = RGBColor(154, 168, 199)
GREEN = RGBColor(52, 211, 153)
RED = RGBColor(248, 113, 113)
PURPLE = RGBColor(167, 139, 250)
DARK = RGBColor(11, 16, 32)

W = 13.333
H = 7.5


def rect(slide, x, y, w, h, fill, radius=True, line=None):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    if radius:
        try:
            shape.adjustments[0] = 0.08
        except Exception:
            pass
    return shape


def text(slide, x, y, w, h, value, size=16, color=TEXT, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, italic=False, spacing=1.0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.text_frame.clear()
    box.text_frame.word_wrap = True
    box.text_frame.vertical_anchor = valign
    box.text_frame.margin_left = 0
    box.text_frame.margin_right = 0
    box.text_frame.margin_top = 0
    box.text_frame.margin_bottom = 0
    lines = value.split("\n")
    for i, line in enumerate(lines):
        p = box.text_frame.paragraphs[0] if i == 0 else box.text_frame.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.name = "Segoe UI"
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def base(prs, kicker, title, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    rect(slide, 0, 0, W, 0.07, CYAN, radius=False)
    text(slide, 0.65, 0.30, 11.5, 0.25, kicker.upper(), 10.5, CYAN, bold=True)
    text(slide, 0.65, 0.58, 12.0, 0.72, title, 27, TEXT, bold=True)
    if subtitle:
        text(slide, 0.65, 1.34, 12.0, 0.45, subtitle, 13.5, MUTED)
    return slide


def footer(slide, n):
    text(slide, 12.2, 7.08, 0.6, 0.25, str(n), 9, MUTED, align=PP_ALIGN.RIGHT)


def bullet(slide, x, y, w, value, color=TEXT, size=14, dot=CYAN):
    rect(slide, x, y + 0.09, 0.09, 0.09, dot, radius=False)
    text(slide, x + 0.24, y, w - 0.24, 0.6, value, size, color)


def card(slide, x, y, w, h, heading, body, accent=CYAN, head_size=16, body_size=12.5):
    rect(slide, x, y, w, h, PANEL)
    rect(slide, x, y, 0.07, h, accent, radius=False)
    text(slide, x + 0.28, y + 0.22, w - 0.5, 0.4, heading, head_size, accent, bold=True)
    text(slide, x + 0.28, y + 0.72, w - 0.5, h - 0.9, body, body_size, MUTED, spacing=1.08)


def rows(slide, x, y, w, data, col1=3.7, row_h=0.72, head=True):
    """Two-column styled table drawn with shapes."""
    total = len(data) * row_h
    rect(slide, x, y, w, total, PANEL)
    for i, (left, right) in enumerate(data):
        ry = y + i * row_h
        if i % 2 == 1:
            rect(slide, x, ry, w, row_h, PANEL2, radius=False)
        if i == 0 and head:
            rect(slide, x, ry, w, row_h, RGBColor(14, 116, 144), radius=False)
            lc, rc = TEXT, TEXT
        else:
            lc, rc = CYAN, MUTED
        text(slide, x + 0.18, ry + 0.15, col1 - 0.25, row_h - 0.2, left, 12.5, lc, bold=True)
        text(slide, x + col1 + 0.1, ry + 0.15, w - col1 - 0.3, row_h - 0.2, right, 12.5, rc)


def screenshot(slide, name, x, y, w):
    path = SHOTS / name
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))


def say(slide, value, y=6.45):
    rect(slide, 0.65, y, 12.0, 0.58, RGBColor(14, 116, 144))
    text(slide, 0.85, y + 0.11, 11.6, 0.42, "SAY:  " + value, 12, TEXT, italic=True)


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # 1 — Title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    rect(s, 0, 0, W, 0.09, CYAN, radius=False)
    rect(s, 7.9, 1.5, 4.8, 4.4, PANEL)
    text(s, 8.2, 1.85, 4.2, 0.4, "THE IDEA IN ONE LINE", 11, CYAN, bold=True)
    text(s, 8.2, 2.35, 4.2, 2.2,
         "Run  →  Trace\nPause  →  Patch\nReplay  →  Recover", 20, TEXT, bold=True, spacing=1.25)
    text(s, 0.8, 1.55, 7.0, 1.1, "AgentCrash", 48, TEXT, bold=True)
    text(s, 0.8, 2.75, 6.9, 1.0, "Debug AI agents like\nyou debug software.", 24, CYAN, bold=True, spacing=1.1)
    text(s, 0.8, 4.25, 6.8, 0.8,
         "A local, open-source debugger for AI agents that\ntake actions and fail in ways logs cannot explain.",
         14.5, MUTED)
    for i, label in enumerate(["Local-first", "Open source", "$0 cost"]):
        rect(s, 0.8 + i * 2.15, 5.45, 1.95, 0.55, PANEL)
        text(s, 0.8 + i * 2.15, 5.57, 1.95, 0.3, label, 12, CYAN, bold=True, align=PP_ALIGN.CENTER)
    text(s, 0.8, 6.75, 11.5, 0.35,
         "Hackathon presentation  ·  github.com/srikishore5727/agentcrash", 11, MUTED)
    footer(s, 1)

    # 2 — Problem
    s = base(prs, "The problem", "Agents fail late. The mistake happens early.",
             "A chatbot answers. An agent does work — many tool calls in one request.")
    rect(s, 0.65, 1.95, 6.0, 4.15, PANEL)
    text(s, 0.95, 2.2, 5.4, 0.35, "WHAT A NORMAL LOG SHOWS", 11, RED, bold=True)
    text(s, 0.95, 2.7, 5.4, 0.5, "ERROR: INVALID_CURRENCY", 17, TEXT, bold=True)
    text(s, 0.95, 3.45, 5.4, 2.2,
         "1  find_order          OK\n2  check_inventory     OK\n3  calculate_total     OK\n"
         "4  format_confirmation  received INR, emitted USD  <-- CAUSE\n"
         "5  charge_card          INVALID_CURRENCY  <-- VISIBLE ERROR",
         12.5, MUTED, spacing=1.16)
    card(s, 7.0, 1.95, 5.65, 1.9, "The gap",
         "The error appeared at step 5. The real mistake was made at step 4. "
         "Logs show the crash, not the chain.", RED)
    card(s, 7.0, 4.05, 5.65, 2.05, "Questions logs cannot answer",
         "What did the agent see? Which step first went wrong? How did the bad "
         "value spread? How do we fix it safely?", BLUE)
    say(s, "An agent can take 50 actions and fail on action 50. Logs only show action 50.")
    footer(s, 2)

    # 3 — Real cost
    s = base(prs, "The problem", "Why this costs real money",
             "Agent failures are not just annoying — they cause real-world harm.")
    items = [
        ("Wrong money", "Agent writes $5,000 instead of 5,000 INR. Wrong payment, unhappy customer.", RED),
        ("Wasted spend", "Agent loops and calls an API 500 times. The bill grows while nobody notices.", PURPLE),
        ("Duplicate actions", "Same email or payment sent twice because a retry was not safe.", BLUE),
        ("Silent wrong answer", "Agent confidently produces a wrong result. No error is ever raised.", CYAN),
    ]
    for i, (h, b, c) in enumerate(items):
        card(s, 0.65 + (i % 2) * 6.15, 2.05 + (i // 2) * 2.25, 5.85, 1.95, h, b, c)
    say(s, "This is a production reliability problem, not a demo problem.")
    footer(s, 3)

    # 4 — Existing tools
    s = base(prs, "The gap", "Existing tools show traces. They do not debug.",
             "Every option leaves the developer doing the hard part manually.")
    rows(s, 0.65, 2.0, 12.0, [
        ("Tool", "Strength  /  Missing"),
        ("Plain logs", "Cheap and universal  /  Crash only, no chain"),
        ("LangSmith, Langfuse, Braintrust", "Tracing and evaluation  /  After the fact, framework-specific, no live control"),
        ("Arize Phoenix / AX", "OpenTelemetry tracing  /  No breakpoints, no evidence-backed cause"),
        ("Research (AgentDebugX, AgentRx)", "Root-cause research  /  CLI-oriented, not an everyday debugger"),
    ], col1=4.0, row_h=0.82)
    say(s, "The missing product: a debugger that works on your own agent, in real time.")
    footer(s, 4)

    # 5 — Product
    s = base(prs, "Our product", "GDB + flight recorder + recovery for AI agents",
             "Three pillars. One simple idea: treat agents like software you can debug.")
    card(s, 0.65, 2.1, 3.85, 3.5, "1  Understand",
         "What happened?\n\nRecord every tool call with input, output, status, time and cost.\n\n"
         "Live timeline and step inspector.", CYAN)
    card(s, 4.74, 2.1, 3.85, 3.5, "2  Diagnose",
         "Why did it happen?\n\nDeterministic contracts C1-C5.\n\n"
         "Root cause, evidence chain and causal graph — no AI guessing.", BLUE)
    card(s, 8.83, 2.1, 3.85, 3.5, "3  Recover",
         "Can we fix it safely?\n\nBreakpoints, live data patching.\n\n"
         "Checkpoint replay with approval before side effects.", GREEN)
    say(s, "Logs show the crash. AgentCrash shows the chain — and lets you fix it live.")
    footer(s, 5)

    # 6 — How it works
    s = base(prs, "How it works", "Connect any agent with one command",
             "No rewrite. No framework lock-in. No API key. No cloud dependency.")
    flow = [
        ("Your agent", "Any language,\nany framework", BLUE),
        ("SDK or 3 HTTP calls", "start / event /\nfinish", CYAN),
        ("Trace store", "Every step\nsaved locally", PURPLE),
        ("Analyzer", "Contracts\nC1-C5", GREEN),
        ("Dashboard", "Timeline, autopsy,\ngraph, breakpoints", CYAN),
        ("Recovery", "Replay +\napproval gate", BLUE),
    ]
    for i, (h, b, c) in enumerate(flow):
        x = 0.65 + i * 2.08
        rect(s, x, 2.25, 1.85, 2.35, PANEL)
        rect(s, x, 2.25, 1.85, 0.08, c, radius=False)
        text(s, x + 0.15, 2.55, 1.55, 0.7, h, 13, c, bold=True, align=PP_ALIGN.CENTER)
        text(s, x + 0.15, 3.35, 1.55, 0.9, b, 11, MUTED, align=PP_ALIGN.CENTER)
        if i < 5:
            text(s, x + 1.87, 3.1, 0.22, 0.4, ">", 18, CYAN, bold=True, align=PP_ALIGN.CENTER)
    rect(s, 0.65, 5.05, 12.0, 0.95, RGBColor(13, 20, 36))
    text(s, 0.95, 5.28, 11.4, 0.5,
         "agentcrash run C:\\Users\\sriki\\agentcrash\\demo_agents\\blog_update MyAgent",
         15, CYAN, bold=True)
    say(s, "We used this exact command on our own agent. We never edited its code.")
    footer(s, 6)

    # 7 — Why different
    s = base(prs, "Why we are different", "Not another observability dashboard",
             "Others help you look. AgentCrash helps you act.")
    rows(s, 0.65, 2.0, 12.0, [
        ("Other tools", "AgentCrash"),
        ("See a run after it ends", "Pause a live agent while it is running"),
        ("Trace plus human guessing", "Deterministic evidence points to the real cause"),
        ("Diagnosis often an LLM guess", "Rules C1-C5, confidence from evidence strength"),
        ("Replay is only for viewing", "Replay is recovery: new run + approval gate"),
        ("One framework, cloud account", "Any language, local-first, $0"),
    ], col1=4.4, row_h=0.72)
    say(s, "We are building the debugger layer that agent tooling is missing.")
    footer(s, 7)

    # 8 — Demo overview
    s = base(prs, "Live showcase", "Four demos, one story",
             "Follow this order. Each demo answers one question.")
    demos = [
        ("1", "Buggy agent fails", "We see one line: INVALID_CURRENCY.", RED),
        ("2", "Find the real cause", "Autopsy points to step 5 with evidence; graph shows the path.", BLUE),
        ("3", "Pause and patch", "Breakpoint, change one value, continue. Agent succeeds.", PURPLE),
        ("4", "Replay + our agent", "Safe recovery, no false alarms, zero-code integration.", GREEN),
    ]
    for i, (n, h, b, c) in enumerate(demos):
        x = 0.65 + (i % 2) * 6.15
        y = 2.05 + (i // 2) * 2.2
        rect(s, x, y, 5.85, 1.95, PANEL)
        rect(s, x + 0.25, y + 0.25, 0.65, 0.65, c)
        text(s, x + 0.25, y + 0.36, 0.65, 0.4, n, 18, DARK, bold=True, align=PP_ALIGN.CENTER)
        text(s, x + 1.1, y + 0.26, 4.5, 0.45, h, 16, TEXT, bold=True)
        text(s, x + 1.1, y + 0.85, 4.5, 0.9, b, 12.5, MUTED)
    say(s, "Now let me show you each one live.")
    footer(s, 8)

    # 9 — Demo 1 buggy
    s = base(prs, "Live demo 1", "Run the buggy agent — then open the timeline",
             "Command: cd demo_agents\\buggy_agent  then  python main.py")
    screenshot(s, "v-02-timeline.png", 6.15, 2.0, 6.5)
    bullet(s, 0.7, 2.1, 5.2, "Agent fails: INVALID_CURRENCY.", RED, 14)
    bullet(s, 0.7, 2.85, 5.2, "Timeline shows every tool call in order.", TEXT, 14)
    bullet(s, 0.7, 3.6, 5.2, "Click step 5: received INR, emitted USD.", TEXT, 14)
    bullet(s, 0.7, 4.35, 5.2, "Autopsy: cause step 5, visible failure step 6, 94%.", TEXT, 14)
    bullet(s, 0.7, 5.1, 5.2, "Causal graph: red arc from cause to failure.", TEXT, 14)
    say(s, "The error appeared at step 6, but the cause was step 5.")
    footer(s, 9)

    # 10 — Demo 2 breakpoint
    s = base(prs, "Live demo 2", "Pause the agent and change its data",
             "Breakpoint on format_confirmation, then run the agent again.")
    screenshot(s, "v-06-paused-controls.png", 6.15, 2.0, 6.5)
    bullet(s, 0.7, 2.1, 5.2, "Purple banner: agent paused. Click Open debugger.", PURPLE, 14)
    bullet(s, 0.7, 2.85, 5.2, "Pause card shows the real input.", TEXT, 14)
    bullet(s, 0.7, 3.6, 5.2, "Patch box is {}. Write only what you change:", TEXT, 14)
    rect(s, 0.9, 4.25, 4.8, 0.6, RGBColor(13, 20, 36))
    text(s, 1.05, 4.4, 4.5, 0.35, '{"buggy": false}', 14, CYAN, bold=True)
    bullet(s, 0.7, 5.1, 5.2, "Continue -> charge_card, send_email, SUCCESS.", GREEN, 14)
    say(s, "We stopped a live agent, changed one value, and continued — no code edit.")
    footer(s, 10)

    # 11 — Demo 3 replay + clean
    s = base(prs, "Live demo 3", "Replay safely. And never invent problems.",
             "Recovery is a new run. The original stays as proof.")
    screenshot(s, "v-07-replay-success.png", 6.15, 2.0, 6.5)
    bullet(s, 0.7, 2.1, 5.2, "Replay from step 5 creates a [replay] run.", TEXT, 14)
    bullet(s, 0.7, 2.85, 5.2, "Status AWAITING APPROVAL = paused before a side effect.", PURPLE, 14)
    bullet(s, 0.7, 3.6, 5.2, "Approve & resume -> SUCCESS.", GREEN, 14)
    bullet(s, 0.7, 4.35, 5.2, "Original failed run is untouched evidence.", TEXT, 14)
    bullet(s, 0.7, 5.1, 5.2, "Clean agent: all green, zero findings.", CYAN, 14)
    say(s, "We never replay destructive actions blindly.")
    footer(s, 11)

    # 12 — Demo 4 our agent
    s = base(prs, "Live demo 4", "The same debugger on our own agent",
             "One command. Zero code changes. Real data changed live.")
    screenshot(s, "b-01-banner.png", 0.65, 2.0, 5.9)
    screenshot(s, "b-03-patched-page.png", 6.75, 2.0, 5.9)
    text(s, 0.65, 5.75, 5.9, 0.5, "Breakpoint on build_html -> agent pauses at step 10.", 12.5, MUTED)
    text(s, 6.75, 5.75, 5.9, 0.5, "Generated page contains the words we typed at the breakpoint.", 12.5, MUTED)
    say(s, "This is my own agent — I never edited its code.")
    footer(s, 12)

    # 13 — Closing
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = BG
    rect(s, 0, 0, W, 0.09, CYAN, radius=False)
    text(s, 0.8, 0.8, 11.8, 0.4, "THE CLOSING QUESTION", 11, CYAN, bold=True)
    text(s, 0.8, 1.45, 11.8, 2.0,
         "If an agent performs 50 actions and fails on action 50,\n"
         "would you rather read 500 lines of logs,\nor click the exact action that caused the failure?",
         26, TEXT, bold=True, spacing=1.2)
    rect(s, 0.8, 3.85, 11.7, 1.15, PANEL)
    text(s, 1.1, 4.15, 11.1, 0.6,
         "Run  ->  Inspect  ->  Diagnose  ->  Pause  ->  Patch  ->  Continue  ->  Replay  ->  Recover",
         17, CYAN, bold=True, align=PP_ALIGN.CENTER)
    text(s, 0.8, 5.5, 11.7, 0.5,
         "AgentCrash — local, open source, free.  Debug AI agents like you debug software.",
         15, TEXT, bold=True)
    text(s, 0.8, 6.3, 11.7, 0.4,
         "github.com/srikishore5727/agentcrash   ·   Live at http://localhost:8000", 12, MUTED)
    footer(s, 13)

    prs.save(OUT)
    print(f"Wrote {OUT} ({len(prs.slides.__iter__.__self__._sldIdLst)} slides)")


if __name__ == "__main__":
    build()
