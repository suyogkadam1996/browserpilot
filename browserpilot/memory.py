"""Remembers the way through a website, so the AI is asked only once per new design.

A way is a list of steps like "type article into the field 'query', click the button 'Find'".
It holds no secrets: only the names of values, never the values.

A remembered step is only an idea, exactly like an idea of the AI. It goes through the same
checks (STOP signs, password only once, the locks). If no step fits the page, the AI is asked.
"""

from browserpilot.eyes import Box

ARTICLE = "{article}"  # stands for the article number, so the way works for every chair


def learn_step(boxes: list[Box], typed: list[tuple[Box, str]], clicked: Box | None, article: str) -> dict:
    """What was done on one page, in words that still make sense tomorrow. Box numbers don't."""
    def name(box: Box) -> list[str]:
        return [box.kind, box.name.replace(article, ARTICLE)]

    return {
        "type": [[*name(box), value] for box, value in typed],
        "click": name(clicked) if clicked else None,
        # A page without a click is the last page. It is recognised by its STOP buttons.
        "stops": sorted(box.name for box in boxes if box.number is None),
    }


def next_step(way: list[dict], position: int, boxes: list[Box], article: str) -> tuple[int, dict] | None:
    """The first remembered step from here on that fits this page, as a plan for these boxes.

    Steps may be left out: a message that was there yesterday may be gone today.
    """
    for index in range(position, len(way)):
        if plan := _plan(way[index], boxes, article):
            return index, plan
    return None


def after(way: list[dict], position: int, step: dict) -> int:
    """The AI did something itself. If that is a remembered step, we go on after it, not before it."""
    return way.index(step, position) + 1 if step in way[position:] else position


def _plan(step: dict, boxes: list[Box], article: str) -> dict | None:
    def find(kind: str, name: str) -> Box | None:
        fitting = [b for b in boxes if b.number and (b.kind, b.name) == (kind, name.replace(ARTICLE, article))]
        # Two with the same name are fine if both lead to the same place. Otherwise better ask the AI.
        same = len({box.leads_to for box in fitting}) == 1 and (len(fitting) == 1 or fitting[0].leads_to)
        return fitting[0] if same else None

    if step["click"] is None:
        stops = sorted(box.name for box in boxes if box.number is None)
        return {"page": "last page", "actions": [{"do": "finished"}]} if stops and stops == step["stops"] else None
    fields = [(find(kind, name), value) for kind, name, value in step["type"]]
    button = find(*step["click"])
    if button is None or any(box is None for box, _ in fields):
        return None
    return {"page": "known page", "actions": [
        *({"do": "type", "box": box.number, "value": value} for box, value in fields),
        {"do": "click", "box": button.number, "label": button.name}]}
