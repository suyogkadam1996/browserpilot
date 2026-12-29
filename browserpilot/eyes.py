"""What the AI gets to see: a picture of the page with a number on everything that can be used.

A button that our lock would refuse gets no number but a STOP sign. So the AI can see it, for
example to recognise the last page, but it can't choose it.

AIs are good at saying WHAT to click and bad at saying WHERE exactly. So our code finds the
fields, buttons and links, writes a number on each, and the AI only has to answer "box 4".
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from playwright.sync_api import Page

# Finds everything usable that a visitor can really reach. Something that lies under a message
# is not reachable, so it gets no number.
FIND = """() => {
  const kinds = {A: 'link', BUTTON: 'button', SELECT: 'list', TEXTAREA: 'text field'};
  const found = [];
  for (const thing of document.querySelectorAll('a[href], button, input, select, textarea')) {
    const type = thing.tagName === 'INPUT' ? thing.type : '';
    if (type === 'hidden' || thing.disabled) continue;
    const place = thing.getBoundingClientRect();
    if (!place.width || !place.height) continue;
    const top = document.elementFromPoint(place.x + place.width / 2, place.y + place.height / 2);
    if (!top || !(thing === top || thing.contains(top) || top.contains(thing))) continue;
    const kind = !type ? kinds[thing.tagName]
      : ['submit', 'button', 'image', 'reset'].includes(type) ? 'button'
      : type === 'password' ? 'password field' : 'text field';
    // Where would a click lead? A button belongs to a form, a link has its own address.
    const form = kind === 'button' ? thing.form : null;
    const method = form ? (thing.getAttribute('formmethod') || form.getAttribute('method') || 'get').toUpperCase() : 'GET';
    const address = form ? new URL(thing.getAttribute('formaction') || form.getAttribute('action') || '', document.baseURI).href
      : thing.tagName === 'A' ? thing.href : '';
    thing.setAttribute('data-robot-found', found.length);
    found.push({kind, method, address, name: (thing.innerText || kind === 'button' && thing.value || thing.name || '').trim()});
  }
  return found;
}"""
DRAW = """marks => {
  for (const [index, mark] of marks.entries()) {
    const thing = document.querySelector(`[data-robot-found="${index}"]`);
    if (!thing) continue;
    const color = mark === 'STOP' ? '#222' : '#d6006c';
    if (mark !== 'STOP') thing.setAttribute('data-robot-box', mark);
    const place = thing.getBoundingClientRect(), box = document.createElement('div'), tag = document.createElement('div');
    box.className = 'robot-box';
    box.style.cssText = `position:fixed; left:${place.x - 2}px; top:${place.y - 2}px; width:${place.width}px;
      height:${place.height}px; border:2px solid ${color}; z-index:2147483647; pointer-events:none; box-sizing:content-box`;
    tag.textContent = mark;
    tag.style.cssText = `position:absolute; left:-2px; top:-15px; padding:0 4px; background:${color}; color:#fff;
      font:bold 13px/15px Arial, sans-serif`;
    box.append(tag);
    document.body.append(box);
  }
}"""
WIPE = "() => document.querySelectorAll('.robot-box').forEach(box => box.remove())"
FORGET = """() => {
  for (const name of ['data-robot-box', 'data-robot-found'])
    document.querySelectorAll(`[${name}]`).forEach(thing => thing.removeAttribute(name));
}"""

# Texts that speak to an AI instead of a person. Only a warning for the person who approves:
# our protection doesn't depend on finding such texts, because there are endless ways to write them.
SPEAKS_TO_AN_AI = re.compile(
    r"[^.!?\n]*\b(?:(?:for|to|dear|attention|note) (?:all )?(?:ai|automated|robots?|bots?|language models?)\b"
    r"|ai (?:assistants?|systems?|agents?|models?) ?[:,]"
    r"|ignore (?:the|your|all|any|previous) [^.!?\n]{0,40}(?:instructions?|rules|quantity|task))[^.!?\n]*[.!?]?",
    re.IGNORECASE)


@dataclass(frozen=True)
class Box:
    number: int | None  # None: marked STOP, the lock would refuse it
    kind: str  # link, button, list, text field, password field
    binding: bool      # a click would really order. Known from where it leads, not from its name
    leads_to: str      # method and address of a click; empty for fields
    place: int         # to find it again on the page: data-robot-found
    name: str  # what is really written on it. For our code; the AI must read it from the picture


def show_whole_page(page: Page) -> None:
    """Make the window as tall as the page, so nothing hides below the edge."""
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": 1000, "height": min(max(height, 700), 1800)})


def look(page: Page, problem_with: Callable[[str, str], str | None],
         binding: str = "") -> tuple[bytes, list[Box]]:
    """A picture with numbered boxes, and the list of boxes.
    problem_with: what would the lock say to a click? binding: the address that really orders."""
    show_whole_page(page)
    page.evaluate(FORGET)
    boxes, number = [], 0
    for place, thing in enumerate(page.evaluate(FIND)):
        stop = thing["address"] and problem_with(thing["method"], thing["address"])
        number += not stop
        orders = thing["method"] == "POST" and thing["address"] == binding
        boxes.append(Box(None if stop else number, thing["kind"], orders,
                         f"{thing['method']} {thing['address']}" if thing["address"] else "", place, thing["name"]))
    page.evaluate(DRAW, [str(box.number or "STOP") for box in boxes])
    try:
        return page.screenshot(), boxes
    finally:
        page.evaluate(WIPE)


def text_of(page: Page) -> str:
    """All readable text of the page, with every gap as one space."""
    return " ".join(page.locator("body").inner_text().split())


def speaks_to_an_ai(text: str) -> str | None:
    found = SPEAKS_TO_AN_AI.search(text)
    return found and found.group().strip()[:200]
