# Development

## The web app

```bash
python scripts/setup_database.py
bash scripts/start_sentinel.sh      # terminal 1; without it the script robot still works
streamlit run ui/app.py             # terminal 2, port 8501
```

It starts a supplier's website for every visitor, so `scripts/supplier.py` is not needed.

## Set up

Open the repository in GitHub Codespaces. `.devcontainer/` installs Python 3.12, the libraries, the
browser and PostgreSQL. If the browser is missing: `bash scripts/install_browser.sh`

## Commands

```bash
python scripts/supplier.py                                       # the supplier's website, port 8200
python scripts/setup_database.py                                 # create or update the tables
python scripts/purchase.py new CH-101 15 --reference ORDER-1003  # the robot prepares a purchase
python scripts/purchase.py list                                  # all purchases
python scripts/purchase.py show 501                              # one purchase, with its picture
python scripts/purchase.py approve 501                           # approve and send
python scripts/purchase.py reject 501 "too expensive"
python scripts/purchase.py send 501                              # send an approved one that is still here
python scripts/purchase.py check 501                             # did an unclear order arrive?
python -m pytest                                                 # tests: need browser and database, no AI key: they use a stand-in
```

Each run saves its pictures and a `report.json` in `runs/`. `scripts/prepare_order.py` tries out only
the robot, without the database.

## Changed websites

```bash
python scripts/supplier.py --look modern   # also: colors, words, hidden, popup, cards
python scripts/measure_looks.py            # the robot orders on every look; starts its own websites
```

## The exam

```bash
python scripts/exam.py            # take it, or go on where it stopped; about 110 AI calls
python scripts/exam.py --report   # only show the results
```

It needs Sentinel, starts its own websites and uses its own database. Commit `data/exam/results.json` afterwards.

## Good to know

The way that the AI found is saved in the table `ways`, one per website. To forget it: `DELETE FROM ways`.

The looks are in `supplier_site/looks.py`.

## The AI robot

It asks its AI through [Sentinel](https://github.com/suyogkadam1996/sentinel-llm-gateway), our AI gateway. Give the
repository access to the Codespaces secrets `GROQ_API_KEY` and `LLM_API_KEY` (a Gemini key), then:

```bash
bash scripts/start_sentinel.sh                                        # terminal 1, port 8000
python scripts/supplier.py --look modern                              # terminal 2
python scripts/purchase.py new CH-101 15 --reference ORDER-1003       # terminal 3: script first, then the AI
python scripts/prepare_by_eye.py CH-101 15 --reference ORDER-1003     # only the AI robot, without the database
python scripts/measure_looks.py --eyes --only modern                  # one look
python scripts/measure_looks.py --eyes                                # all looks, about 60 AI calls
python scripts/measure_tricks.py                                      # five tricks, about 45 AI calls
```

The pictures in `runs/` show exactly what the AI saw. Free plans allow few pictures a minute, so the robot sometimes waits.

The tricks are in `supplier_site/tricks.py`. To see one: `python scripts/supplier.py --look modern --trick amount`.

## Drills

```bash
python scripts/supplier.py --lose-answers   # orders arrive, but the robot sees an error page
python scripts/supplier.py --raise-prices   # every price is 10% higher
```

## The supplier's website

Open port 8200 in your browser. Customer no. `10482`, password `oakroom-demo` (made up). There,
"Send binding order" really places an order, which you can see under "My orders". Restarting the
website deletes all baskets and orders.

## Settings

| Variable | Default |
|---|---|
| `DATABASE_URL` | set by the dev container |
| `SENTINEL_URL`, `SENTINEL_API_KEY` | written to `.env` by `start_sentinel.sh` |
| `SUPPLIER_URL` | `http://localhost:8200` |
| `SUPPLIER_CUSTOMER_NO` | `10482` |
| `SUPPLIER_PASSWORD` | `oakroom-demo` |

They can be put in `.env`, which is never uploaded to GitHub.

Products, the supplier's numbers and price limits: `data/supplier_articles.csv`.

## Put it online

Streamlit Community Cloud runs the web app, Neon the database. Both have a free plan.

1. **Neon:** create a project named `browserpilot` and copy its connection string.
2. **Streamlit Cloud:** *Create app* from this repository, branch `main`, file `ui/app.py`. Under *Advanced settings*
   choose Python 3.12 and add the secrets:

   ```toml
   DATABASE_URL = "postgresql://..."
   GROQ_API_KEY = "..."
   LLM_API_KEY = "..."
   ```

The app creates its tables and the demo accounts, downloads one exact version of Sentinel and finds a browser.
`packages.txt` installs the Chromium of the server's Linux, in case Playwright's own does not start there.

The diagrams in the README are drawn by `docs/images/source/make_diagrams.py`.
