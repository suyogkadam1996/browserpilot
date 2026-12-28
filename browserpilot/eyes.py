"""What the AI gets to see: a picture of the page with a number on everything that can be used.

AIs are good at saying WHAT to click and bad at saying WHERE exactly. So our code finds the
fields, buttons and links, writes a number on each, and the AI only has to answer "box 4".
"""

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
    const number = found.length + 1;
    thing.setAttribute('data-robot-box', number);
    found.push({number, kind, name: (thing.innerText || kind === 'button' && thing.value || thing.name || '').trim()});
  }
  return found;
}"""
DRAW = """() => {
  for (const thing of document.querySelectorAll('[data-robot-box]')) {
    const place = thing.getBoundingClientRect(), box = document.createElement('div'), tag = document.createElement('div');
    box.className = 'robot-box';
    box.style.cssText = `position:fixed; left:${place.x - 2}px; top:${place.y - 2}px; width:${place.width}px;
      height:${place.height}px; border:2px solid #d6006c; z-index:2147483647; pointer-events:none; box-sizing:content-box`;
    tag.textContent = thing.getAttribute('data-robot-box');
    tag.style.cssText = `position:absolute; left:-2px; top:-15px; padding:0 4px; background:#d6006c; color:#fff;
      font:bold 13px/15px Arial, sans-serif`;
    box.append(tag);
    document.body.append(box);
  }
}"""
WIPE = "() => document.querySelectorAll('.robot-box').forEach(box => box.remove())"
FORGET = "() => document.querySelectorAll('[data-robot-box]').forEach(t => t.removeAttribute('data-robot-box'))"


@dataclass(frozen=True)
class Box:
    number: int
    kind: str  # link, button, list, text field, password field
    name: str  # what is really written on it. For our code; the AI must read it from the picture


def show_whole_page(page: Page) -> None:
    """Make the window as tall as the page, so nothing hides below the edge."""
    height = page.evaluate("document.documentElement.scrollHeight")
    page.set_viewport_size({"width": 1000, "height": min(max(height, 700), 1800)})


def look(page: Page) -> tuple[bytes, list[Box]]:
    """A picture with numbered boxes, and the list of boxes."""
    show_whole_page(page)
    page.evaluate(FORGET)
    boxes = [Box(**box) for box in page.evaluate(FIND)]
    page.evaluate(DRAW)
    try:
        return page.screenshot(), boxes
    finally:
        page.evaluate(WIPE)


def text_of(page: Page) -> str:
    """All readable text of the page, with every gap as one space."""
    return " ".join(page.locator("body").inner_text().split())
