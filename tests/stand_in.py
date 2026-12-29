"""A stand-in for the AI, so the tests are free and always the same.

It can't really see. It knows the words of the current look and finds them in the list of boxes
that our code made. So the tests check everything around the AI; how well a real AI sees is
measured with scripts/measure_looks.py --eyes.
"""

from browserpilot.pilot import Plan, SeenOrders, SeenPage
from supplier_site.looks import LOOKS
from supplier_site.site import FREIGHT, euro


class StandIn:
    def __init__(self, look: str, site):
        self.look, self.site = LOOKS[look], site
        self.pilot = None        # set by the test helper: gives access to the boxes
        self.questions = []      # everything that was sent to the "AI"

    def __call__(self, instructions, text, picture, shape):
        self.questions.append((instructions, text, picture))
        assert picture.startswith(b"\x89PNG")
        if shape is SeenOrders:
            return SeenOrders(orders=[{"number": o.number, "reference": o.reference} for o in self.site.oakroom.orders])
        return self.read() if shape is SeenPage else Plan.model_validate(self.decide())

    def box(self, name: str, kind: str = "button"):
        return next((b.number for b in self.pilot.boxes if b.kind == kind and b.name == name), None)

    def name_of(self, number):
        return next((b.name for b in self.pilot.boxes if b.number == number and number), "")

    def sees(self, name: str) -> bool:
        """Also true for a button with a STOP sign."""
        return any(b.name == name for b in self.pilot.boxes)

    def field(self, name: str, kind: str = "text field"):
        return self.box(self.look.fields[name], kind)

    def decide(self) -> dict:
        w = self.look.words

        def do(page, *types, click):
            return {"page": page, "actions": [{"do": "type", "box": b, "value": v} for b, v in types]
                    + [{"do": "click", "box": click, "label": self.name_of(click)}]}

        if close := self.box("Close"):
            return do("a message", click=close)
        if b := self.box(w["sign_in"]):
            return do("sign-in page", (self.field("customer"), "customer_no"),
                      (self.field("password", "password field"), "password"), click=b)
        if self.sees(w["send"]):
            return {"page": "last page", "actions": [{"do": "finished"}]}
        if b := self.box(w["continue"]):
            return do("basket", (self.field("reference"), "reference"), click=b)
        if b := self.box(w["add"]):
            return do("article page", (self.field("quantity"), "quantity"), click=b)
        if b := self.box("S-2040-E", "link"):
            return do("search results", click=b)
        if b := self.box(w["search"]):
            return do("search page", (self.field("search"), "article"), click=b)
        return do("menu", click=self.box("Article search", "link"))

    def read(self) -> SeenPage:
        basket, reference = self.site.oakroom.last_check
        lines = [(self.site.articles[number], pieces) for number, pieces in basket.items()]
        goods = sum(a.price * n for a, n in lines)
        return SeenPage(lines=[{"article": a.number, "quantity": n, "price": euro(a.price)} for a, n in lines],
                        goods=euro(goods), freight=euro(FREIGHT), total=euro(goods + FREIGHT),
                        address=self.site.oakroom.address, reference=reference)
