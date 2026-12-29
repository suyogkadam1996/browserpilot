"""Different looks of the same website. The shop behind it stays the same: same products, same
prices, same addresses. Only what a visitor sees, or what is hidden in the page, changes.

    python scripts/supplier.py --look modern
"""

from dataclasses import dataclass, field

OLD_WORDS = {
    # buttons
    "sign_in": "Sign in", "search": "Search", "add": "Put in basket", "continue": "Continue to order",
    "remove_all": "Empty basket", "send": "Send binding order", "back": "Back to basket",
    # headings and messages
    "menu": "MAIN MENU", "basket": "ORDER BASKET", "empty": "THE BASKET IS EMPTY", "check": "CHECK YOUR ORDER",
    "orders": "MY ORDERS", "no_orders": "NO ORDERS", "thanks": "THANK YOU FOR YOUR ORDER",
    "nothing": "NOTHING FOUND", "wrong": "CUSTOMER NO. OR PASSWORD WRONG",
    # labels
    "price": "Price per piece", "stock": "In stock", "quantity": "Quantity", "reference": "Your reference",
    "goods": "Goods", "freight": "Freight", "total": "Total", "address": "Delivery address",
    # words that so far were the same in every look
    "title": "DEALER SIGN IN", "customer_no": "Customer no.", "password": "Password", "home": "Home",
    "products": "Products", "sign_out": "Sign out", "search_page": "ARTICLE SEARCH", "article": "ARTICLE",
    "search_hint": "Article no. or text", "search_link": "Article search", "basket_link": "Order basket",
    "orders_link": "My orders", "article_no": "Article no.", "text": "Text", "days": "Delivery time",
    "days_unit": "days", "order": "Order", "of": "of", "welcome": "Welcome", "next": "Next",
    "delivery": "Delivery details",
}
NEW_WORDS = {
    **OLD_WORDS,
    "sign_in": "Log in", "search": "Find", "add": "Add to cart", "continue": "Go to checkout",
    "remove_all": "Remove all items", "send": "Buy now", "back": "Change cart",
    "menu": "Welcome back", "basket": "Your cart", "empty": "Your cart is empty", "check": "Checkout",
    "orders": "Order history", "no_orders": "You have not ordered anything yet", "thanks": "We received your order",
    "nothing": "No results", "wrong": "These sign-in details are not correct",
    "price": "Unit price", "stock": "Available", "quantity": "Pieces", "reference": "Your order note",
    "goods": "Subtotal", "freight": "Shipping", "total": "To pay", "address": "Ship to",
}
OLD_FIELDS = {"customer": "f_custno", "password": "f_pass", "search": "q", "quantity": "f_qty", "reference": "f_ref"}
NEW_FIELDS = {"customer": "login_id", "password": "login_key", "search": "query", "quantity": "amount",
              "reference": "note"}


@dataclass(frozen=True)
class Look:
    about: str
    words: dict = field(default_factory=lambda: OLD_WORDS)    # what a person reads
    fields: dict = field(default_factory=lambda: OLD_FIELDS)  # hidden names; a person never sees them
    cards: bool = False                                       # built from boxes instead of tables
    popup: bool = False                                       # a message covers the page until it is closed
    details: bool = False     # search also shows similar articles, and every row has the same link "Details"
    extra_step: bool = False  # one more page between the basket and the last page
    busy: bool = False        # cookie banner, newsletter, advertising
    stepper: bool = False     # the quantity is already filled in and has - and + buttons
    theme: tuple = ("#7a3b2e", "#f7f3ec", "#ffffff", "#2d2a26")  # cards only: main color, page, boxes, text
    page_color: str = "#D8D4C8"
    title_color: str = "#5A3A1E"
    bar_color: str = "#EFE6C8"


LOOKS = {
    "old": Look("the website as it always was"),
    "colors": Look("only new colors", page_color="#CFE0E8", title_color="#1E3F5A", bar_color="#DCEBF2"),
    "words": Look("buttons and headings have new names", words=NEW_WORDS),
    "hidden": Look("looks the same, but the hidden field names are new", fields=NEW_FIELDS),
    "popup": Look("a message covers the page until somebody closes it", popup=True),
    "cards": Look("boxes instead of tables, and the last two buttons changed places", cards=True),
    "modern": Look("everything at once: a complete redesign", NEW_WORDS, NEW_FIELDS, cards=True, popup=True),
}
