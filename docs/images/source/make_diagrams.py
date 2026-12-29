"""Draws the README diagrams as SVG and PNG (diagrams as code).

Run:  python docs/images/source/make_diagrams.py
Edit the boxes and arrows below to change a diagram.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from svgkit import *  # noqa: E402,F403

BROWN = "#7a6a3a"

# ======================= 1. PROCESS FLOW (swimlanes) =======================
s = SVG(2200, 720)
s.lane(20, 20, 2160, 130, "Ben", "#fbfdfc", GREEN)
s.lane(20, 150, 2160, 390, "BrowserPilot", BLUE_BG, BLUE)
s.lane(20, 540, 2160, 160, "Nina", "#fbfdfc", BROWN)

s.pill(180, 85, 200, 46, "Needs 15 chairs")
s.pill(1110, 85, 210, 46, "Decides himself")
s.pill(2060, 85, 200, 46, "Chairs ordered")

s.box(180, 280, 180, 74, ["Script robot", "signs in, fills in the order,", "2 seconds, no AI"], stroke=BLUE)
s.diamond(410, 280, 170, 116, ["Reached the", "last page?"])
s.diamond(640, 280, 170, 116, ["Website", "looks new?"])
s.box(880, 280, 200, 84, ["AI robot", "looks at pictures and", "chooses numbered boxes"], stroke=BLUE)
s.diamond(1110, 280, 160, 116, ["Found", "the way?"])
s.box(1110, 455, 220, 74, ["Check the last page", "article, quantity, price,", "sums, address, reference"], stroke=BLUE)

s.diamond(1330, 455, 140, 110, ["All ok?"])
s.box(1330, 620, 210, 74, ["Sees picture, checks", "and warnings", "takes minutes or days"])
s.diamond(1580, 620, 150, 110, ["Approve?"])
s.pill(1800, 620, 170, 46, "Closed")

s.box(1580, 455, 190, 64, ["Fill in again", "and compare every value"], stroke=BLUE)
s.diamond(1580, 280, 160, 116, ["Still the", "same?"])
s.box(1820, 280, 190, 74, ["Send it once", "one key opens the lock", "for one click"], stroke=BLUE)
s.box(2060, 280, 180, 74, ["Look in My orders", "the supplier's list", "is the only proof"], stroke=BLUE)

s.arrow([(180, 108), (180, 241)])
s.arrow([(270, 280), (323, 280)])
s.arrow([(410, 338), (410, 455), (998, 455)], label="yes", label_at=(700, 455))
s.arrow([(495, 280), (553, 280)], label="no", label_at=(524, 262))
s.arrow([(725, 280), (778, 280)], label="yes", label_at=(751, 262))
s.arrow([(640, 222), (640, 85), (1003, 85)], label="no: sold out, too expensive", label_at=(810, 85))
s.arrow([(980, 280), (1028, 280)])
s.arrow([(1110, 222), (1110, 110)], label="no", label_at=(1110, 180))
s.arrow([(1110, 338), (1110, 416)], label="yes", label_at=(1110, 376))
s.arrow([(1220, 455), (1258, 455)])
s.arrow([(1330, 510), (1330, 581)], label="yes", label_at=(1330, 540))
s.arrow([(1330, 400), (1330, 168), (1170, 168), (1170, 110)], label="no", label_at=(1330, 330))
s.arrow([(1435, 620), (1503, 620)])
s.arrow([(1655, 620), (1713, 620)], label="no", label_at=(1684, 602))
s.arrow([(1580, 565), (1580, 489)], label="yes", label_at=(1580, 526))
s.arrow([(1580, 423), (1580, 340)])
s.arrow([(1500, 280), (1430, 280), (1430, 85), (1217, 85)], label="no: a new price", label_at=(1325, 85))
s.arrow([(1660, 280), (1723, 280)], label="yes", label_at=(1691, 262))
s.arrow([(1915, 280), (1968, 280)])
s.arrow([(2060, 243), (2060, 110)])
(HERE / "process-flow.svg").write_text(s.render())

# ======================= 2. ARCHITECTURE =======================
a = SVG(1620, 720)
for x, label in [(110, "People"), (330, "Interfaces"), (740, "Core"), (1170, "AI models"), (1470, "Data")]:
    a.add(f'<text x="{x}" y="34" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" '
          f'letter-spacing="1.5" fill="{MUTED}">{label.upper()}</text>')

a.box(110, 180, 150, 52, ["Ben", "purchasing"], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(110, 290, 150, 52, ["Nina", "manager"], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(330, 235, 180, 90, ["Web app", "Streamlit · sign-in", "live view · approvals"])
a.box(330, 390, 180, 60, ["Command line", "the same rules"])

a.group(520, 60, 440, 430, "One purchase", "#f7faff", BLUE)
a.box(630, 140, 180, 70, ["Script robot", "fast, no AI,", "always first"], stroke=BLUE)
a.box(850, 140, 180, 70, ["AI robot", "only when the", "script is lost"], stroke=BLUE)
a.box(740, 245, 400, 56, ["Checks", "article, quantity, price, sums, address · no AI"], stroke=BLUE)
a.box(740, 335, 400, 56, ["Approval", "for exactly one page; one key per approval"], stroke=BLUE)
a.box(740, 430, 400, 66, ["Locked browser (Playwright)", "one website only · may not send an order", "unless a key opens it, once"], stroke=GOLD, )
a.box(740, 620, 400, 76, ["Supplier's website", "another company: no API, no shared code,", "in this project our own copy"], stroke=BROWN, dash="5 4")

a.group(1060, 100, 220, 330, "Sentinel gateway", "#fbfaf4", GOLD)
a.box(1170, 175, 186, 74, ["Keys and budget", "call log,", "switches to a backup"], stroke=GOLD)
a.box(1170, 275, 186, 60, ["Qwen on Groq", "reads pictures"], stroke=GOLD)
a.box(1170, 370, 186, 60, ["Google Gemini", "backup"], stroke=GOLD, dash="5 4")

a.box(1470, 175, 210, 80, ["Product list", "our numbers, theirs,", "highest price"], stroke=INK)
a.box(1470, 350, 210, 160, ["PostgreSQL", "purchases · approvals", "pictures · warnings", "the remembered way"], stroke=INK)
a.box(1170, 620, 220, 70, ["Exam", "34 purchases,", "6 unseen designs"], stroke=GOLD, dash="5 4")
a.box(1470, 620, 210, 60, ["Exam results", "checked on every push"], fill="#fafafa", stroke=LINE)

a.arrow([(185, 180), (212, 180), (212, 220), (238, 220)])
a.arrow([(185, 290), (212, 290), (212, 250), (238, 250)])
a.arrow([(420, 235), (518, 235)])
a.arrow([(420, 390), (518, 390)])
a.arrow([(720, 140), (758, 140)], label="lost", label_at=(739, 118))
a.arrow([(630, 175), (630, 215)])
a.arrow([(850, 175), (850, 215)])
a.arrow([(740, 273), (740, 305)])
a.arrow([(740, 363), (740, 395)])
a.arrow([(740, 463), (740, 580)], label="clicks and types like a person", label_at=(740, 530))
a.arrow([(940, 140), (1000, 140), (1000, 175), (1075, 175)], label="pictures", label_at=(1005, 120))
a.arrow([(1170, 212), (1170, 243)])
a.arrow([(1170, 305), (1170, 338)], dashed=True)
a.arrow([(960, 460), (1470, 460), (1470, 432)], label="every step, picture and decision", label_at=(1190, 460))
a.arrow([(1470, 135), (1470, 80), (962, 80)], label="what we buy, highest price", label_at=(1250, 80))
a.arrow([(1280, 620), (1363, 620)])
a.arrow([(1060, 620), (942, 620)], label="orders", label_at=(1000, 600))
(HERE / "architecture.svg").write_text(a.render())

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    for name, drawing in (("process-flow", s), ("architecture", a)):
        page = browser.new_page(viewport={"width": drawing.w, "height": drawing.h}, device_scale_factor=1.5)
        page.goto((HERE / f"{name}.svg").as_uri())
        page.screenshot(path=HERE.parent / f"{name}.png")
    browser.close()
print("written")
