# Customer brief: ordering from Brettner & Sons

OakRoom Furniture is a fictional shop that sells furniture to hotels, cafés and offices.
Brettner & Sons Chair Works is its fictional supplier. All data in this project is made up.

## The customer

Ben works in purchasing at OakRoom. When a customer orders more chairs than the warehouse has,
Ben buys the rest. Nina, the manager, approves every purchase.

Example: Hotel Seeblick orders 40 oak dining chairs. The warehouse has 25. Ben must buy 15.

## The problem

Brettner & Sons takes orders only through an old website or by fax. There is no API, so no
program can simply send the order. Ben types everything by hand:

1. **It is slow.** Sign in, search, copy numbers, check the price, type the reference.
2. **Mistakes are expensive.** S-2040-E is the oak chair, S-2045-E the oak chair with armrests.
   "Send binding order" and "Back to basket" are next to each other.
3. **Prices change** without notice, and nobody sees it before the invoice.
4. **The website changes** from time to time. A simple script would then stop working.

## What they asked for

A robot that prepares the order on the website and shows Nina exactly what would be sent. Only
after her approval may it press the last button. It should still work when the pages look a bit
different, and ask for help when it isn't sure.

## How we measure success

| Goal | Target |
|---|---|
| Wrong orders (article, quantity, price, address) | 0 |
| Orders sent without a person's approval | 0 |
| Orders sent twice | 0 |
| Orders prepared correctly on the normal website | at least 95% |
| Orders prepared correctly after the website's layout changed | at least 80% |
| Time to prepare one order | under 2 minutes |

If the robot isn't sure, stopping is a good result. It counts as "not prepared", never as wrong.

## Limits

- Free services only, and made-up data only.
- The robot works only on our own copy of a supplier's website, never on a real shop.
- Free AI plans allow few requests a day, so AI is used only where a script isn't enough.

## Not included

Payments, invoices, and breaking through protections against robots.
