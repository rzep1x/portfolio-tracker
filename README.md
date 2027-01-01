# Portfolio Tracker

![CI](https://github.com/rzep1x/portfolio-tracker/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.14-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A broker-agnostic investment portfolio tracker for people who hold several
brokerage accounts in different currencies — with profit split into the part
earned on price and the part earned (or lost) on currency.

<!-- After v1: add a link to the live demo and a screenshot here. -->

> **Status:** early development. The domain layer (money, transactions,
> positions, accounts, holdings, portfolio) and a parser for XTB "Cash
> Operations" exports are in place and covered by unit tests. Profit is
> computed in both the instrument and the account currency. NBP exchange rates
> can be fetched through the Frankfurter API. The service layer loads a
> portfolio from XTB files, sums its cash in one currency and rebuilds the
> portfolio in a base currency, using the rates from the transaction dates.
> Next up: instrument prices and a Streamlit dashboard — see the
> [Roadmap](#roadmap).

## Why

Many investors split their money across several accounts at one broker
(e.g. separate PLN, EUR and USD accounts plus a tax-advantaged retirement
account), move cash between them and convert currencies along the way.
Typical tracking apps either ignore that structure or mix it up, so it is hard
to answer simple questions:

- How much did I actually earn on a position — and how much of it came from
  the exchange rate rather than the price?
- What did currency conversions between my accounts cost me?
- How does my portfolio compare with simply buying an index fund?

## Planned features (v1)

- **Import** — load transaction history from XTB (Excel export) for several
  accounts at once.
- **Portfolio** — positions with quantity, average cost, market value,
  allocation, price gain, currency gain, dividends and total return, in your
  base currency (e.g. PLN).
- **Benchmark** — compare your portfolio with "what if the same deposits had
  gone into an index ETF", with currency effects included.
- **Dashboard** — a Streamlit app with a positions table and charts, deployed
  as a public demo on sample data.

## Design principles

- **Transactions are the single source of truth.** Positions, balances and
  the portfolio are never stored — they are recomputed from transactions.
- **Accounts are computed separately, then combined.** Each account is
  calculated on its own; the portfolio view groups finished positions of the
  same ticker into holdings.
- **Profit in two currencies.** Each position keeps its cost and profit in the
  instrument currency and in the account currency. The account amounts use the
  exchange rates of the actual trades. Profit in the account currency is split
  into a price part and an exchange rate part. Holdings sum the instrument
  currency amounts, and the account currency amounts when all their accounts
  share one currency.
- **Base currency by replaying history.** To get profit in one currency, each
  transaction is converted at the NBP rate from its own date and the portfolio
  is rebuilt from the converted transactions. The original portfolio stays
  unchanged and is still used for the current value of cash.
- **Exact money arithmetic.** All amounts use `Decimal`, never `float`, and
  are not rounded during calculations — only for display.
- **No silent currency mixing.** Adding or comparing amounts in different
  currencies raises an error; conversion is always explicit.
- **One ticker = one listing** (e.g. `VWCE.DE`), traded in one currency.
- **Full history per account.** Each account is built from its complete
  transaction history.
- **Broker-agnostic core.** Broker-specific logic lives only in import
  parsers; the domain knows nothing about any particular broker.
- **Pure domain layer.** No database, HTTP or external API calls in
  `domain/`; exchange rates and the base currency are passed in.
- **Interfaces share one service layer.** The Streamlit app and the REST API
  call the same services, so business logic is never duplicated in a UI.

## Architecture

Target architecture — today only the domain layer, the XTB parser, fetching of
exchange rates and the portfolio service exist:

```
UI (Streamlit, later React)  ─┐
REST API (FastAPI)           ─┴─▶ Services ─┬─▶ Domain (pure logic)
                                            ├─▶ Parsers (XTB, more later)
                                            ├─▶ Market data (prices, NBP rates)
                                            └─▶ Repositories ─▶ PostgreSQL
```

```
src/portfolio_tracker/
├── domain/            # money, transactions, positions, accounts, holdings, portfolio,
│                      # conversion to a base currency
├── market_data/       # NBP exchange rates (via the Frankfurter API)
├── parsers/           # broker exports -> domain transactions (XTB)
└── services/          # loads exports and rates, passes them to the domain
tests/
├── domain/            # unit tests for the domain layer
├── market_data/       # unit tests for market data, without network access
├── parsers/           # unit tests for the parsers
└── services/          # unit tests for the services, without network access
```

## Tech stack

| Area            | Now                          | Planned                                          |
|-----------------|------------------------------|--------------------------------------------------|
| Language        | Python 3.14                  |                                                  |
| Tooling         | uv, ruff, mypy (strict)      |                                                  |
| Testing / CI    | pytest, GitHub Actions       | coverage report, integration tests on PostgreSQL |
| Import          | openpyxl (XTB XLSX exports)  |                                                  |
| Market data     | requests, Frankfurter API (NBP exchange rates) | Stooq / yfinance (prices) |
| Data            | —                            | PostgreSQL, SQLAlchemy, Alembic, Docker          |
| Interfaces      | —                            | Streamlit (v1); FastAPI, React + TypeScript (later) |

## Getting started

Requires [uv](https://docs.astral.sh/uv/) (it installs the right Python
version automatically). Python 3.14 is required: the code relies on its
deferred evaluation of annotations (PEP 649).

```bash
git clone https://github.com/rzep1x/portfolio-tracker.git
cd portfolio-tracker
uv sync
```

Run the same checks as CI:

```bash
uv run ruff check .
uv run ruff format --check
uv run mypy
uv run pytest
```

## Roadmap

The order below is the general direction and may change.

### v1

- [x] Domain model: money, transactions, positions, accounts, holdings, portfolio
- [x] CI: linting, formatting, strict type checking, tests
- [x] Domain refinements: profit in account currency
- [x] Broker import: XTB parser
- [ ] Synthetic XTB sample file
- [x] Market data: NBP exchange rates
- [x] Portfolio in base currency: cost, profit and dividends converted at the
      NBP rates of the transaction dates
- [x] Holdings: market value at a given price, and unrealized gain split into
      price and currency
- [ ] Market data: prices; portfolio value and allocation
- [ ] Total return in base currency, including net deposits and cash
- [ ] Benchmark comparison
- [ ] Streamlit dashboard, deployed as a public demo
- [ ] Storage: PostgreSQL in Docker, SQLAlchemy models, Alembic migrations,
      repositories

### After v1

- [ ] AI assistant: chat with tool calling over your portfolio
- [ ] REST API (FastAPI) and web frontend (React + TypeScript)
- [ ] Instrument model ([#5](https://github.com/rzep1x/portfolio-tracker/issues/5))

Later ideas: ETF breakdown into underlying companies, dividend calendar,
target allocation, stock splits, tax report (PIT-38), mobile-friendly PWA,
multi-user accounts, more brokers.

## Development

- Work happens on short-lived branches (`feature/`, `fix/`, `refactor/`,
  `docs/`, `chore/`) merged through pull requests.
- Every pull request must pass CI: ruff, mypy (strict) and pytest.
- Tests use synthetic data only — no real broker exports are committed.

## License

[MIT](LICENSE)

## Author

Filip Rzepkowski — [GitHub](https://github.com/rzep1x) ·
[LinkedIn](https://www.linkedin.com/in/filip-rzepkowski-9363333b5/)
