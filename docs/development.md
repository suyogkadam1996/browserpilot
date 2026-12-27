# Development

## Set up

Open the repository in GitHub Codespaces. `.devcontainer/` installs Python 3.12, the libraries, the
browser and PostgreSQL (not used yet). If the browser is missing: `bash scripts/install_browser.sh`

## Commands

```bash
python scripts/supplier.py                                        # the supplier's website, port 8200
python scripts/prepare_order.py CH-101 15 --reference ORDER-1003  # prepare one order
python -m pytest                                                  # tests: need the browser, no AI key
```

Each run saves its pictures and a `report.json` in `runs/`. Exit code 0 means "ready for a person",
1 means "stopped".

## The supplier's website

Open port 8200 in your browser. Customer no. `10482`, password `oakroom-demo` (made up). There,
"Send binding order" really places an order, which you can see under "My orders". Restarting the
website deletes all baskets and orders.

## Settings

| Variable | Default |
|---|---|
| `SUPPLIER_URL` | `http://localhost:8200` |
| `SUPPLIER_CUSTOMER_NO` | `10482` |
| `SUPPLIER_PASSWORD` | `oakroom-demo` |

They can be put in `.env`, which is never uploaded to GitHub.

Products, the supplier's numbers and price limits: `data/supplier_articles.csv`.
