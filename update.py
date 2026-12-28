"""Rebuilds README.md and the two CSV files from the free CryptoMarkets API. Standard library only: python3 update.py"""
import csv
import json
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://cryptomarkets.cc/v1/notices/wallets/now"
SITE = "https://cryptomarkets.cc"
REPO = "https://github.com/cryptomarkets-cc/crypto-withdrawals-suspended"
UA = f"crypto-withdrawals-suspended/1.0 (+{REPO})"
HERE = Path(__file__).resolve().parent
CLOSED = HERE / "data" / "closed-now.csv"
NOTICES = HERE / "data" / "suspension-notices.csv"
GAPS = HERE / "data" / "price-gaps.csv"
GAP_FIELDS = ["day_utc", "coin", "exchange", "price_usd", "median_elsewhere_usd", "exchanges_elsewhere", "gap_pct", "closed_by"]
# Exchanges with a page of their own closed wallets.
PAGES = {"Binance": "binance", "Bybit": "bybit", "Coinbase": "coinbase", "KuCoin": "kucoin", "MEXC": "mexc", "Gate": "gate", "Bitget": "bitget", "Upbit": "upbit", "Bithumb": "bithumb", "Kraken": "kraken", "XT.COM": "xt",
         "WhiteBIT": "whitebit", "Bitvavo": "bitvavo", "Bitstamp": "bitstamp", "Bitfinex": "bitfinex", "Bitrue": "bitrue"}
FIELDS = ["published_utc", "exchange", "coin", "network", "closed", "takes_effect_utc", "opened_again_utc", "title", "notice"]
CREDIT = f"Data: [CryptoMarkets]({SITE})"
WHAT = {"both": "deposits and withdrawals", "deposits": "deposits", "withdrawals": "withdrawals", "maintenance": "wallet maintenance"}


def fetch() -> dict:
    with urllib.request.urlopen(urllib.request.Request(API, headers={"User-Agent": UA}), timeout=60) as r:
        return json.load(r)


def md(s: str) -> str:
    return s.replace("|", "\\|").replace("[", "\\[").replace("]", "\\]").replace("<", "&lt;").replace("\n", " ")


def day(iso: str) -> str:
    d = datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{d:%b} {d.day}, {d.year}" + (f", {iso[11:16]} UTC" if len(iso) > 10 else "")


def names(items: list) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}" if items else ""


def subject(n: dict) -> str:
    """What the notice is about, as its title says it: a coin, a network, or a coin on a network."""
    if n["asset"] and n["network"]:
        return f"{n['asset']} on {n['network']}"
    return n["asset"] or (f"{n['network']} network" if n["network"] else "see the notice")


def closed_coins(d: dict) -> list:
    """The coins the exchanges' own data shows closed, those on the most exchanges first."""
    coins = (d.get("closedNow") or {}).get("coins") or []
    return sorted(coins, key=lambda c: (-len(set(c["withdrawalsClosedOn"]) | set(c["depositsClosedOn"])), -len(c["withdrawalsClosedOn"]), c["asset"]))


def coin_table(coins: list) -> list:
    return ["| Coin | Withdrawals closed on | Deposits closed on | Seen closing |", "|---|---|---|---|"] + [
        f"| {link(c['asset'])} | {', '.join(c['withdrawalsClosedOn']) or 'open'} | {', '.join(c['depositsClosedOn']) or 'open'} | {day(c['firstSeenClosedAt'][:16]) if c.get('firstSeenClosedAt') else ''} |" for c in coins]


def link(asset: str) -> str:
    return f"[{md(asset)}]({SITE}/markets/{asset.lower()})" if asset.isascii() and asset.isalnum() else md(asset)


def notice_table(rows: list) -> list:
    return ["| Announced | Exchange | Coin or network | Closed | Exchange's notice |", "|---|---|---|---|---|"] + [
        f"| {day(n['publishedAt'][:16])} | {md(n['exchange'])} | {md(subject(n))} | {WHAT.get(n['suspended'], n['suspended'])}{' from ' + day(n['effectiveAt'][:10]) if n.get('effectiveLater') and n.get('effectiveAt') else ''} | [{md(n['title'])}]({n['url']}) |" for n in rows]


def place(exchange: str) -> str:
    return f"[{md(exchange)}]({SITE}/exchanges/withdrawals/{PAGES[exchange]})" if exchange in PAGES else md(exchange)


def gaps(d: dict) -> list:
    """Coins whose price on an exchange that closed their wallet has come apart from the other exchanges, the widest first."""
    return (d.get("priceGaps") or {}).get("coins") or []


def apart(g: dict) -> str:
    return f"{abs(g['gapPct']):.1f}% {'above' if g['gapPct'] > 0 else 'below'}"


def usd(p: float) -> str:
    return f"${p:,.2f}" if p >= 1 else "$" + f"{p:.10f}".rstrip("0") if p else "$0"


def gap_table(rows: list) -> list:
    return ["| Coin | Exchange | Price there | Median of the others | Difference | Closed, as known from |", "|---|---|---|---|---|---|"] + [
        f"| {link(g['asset'])} | {place(g['exchange'])} | {usd(g['price'])} | {usd(g['medianElsewhere'])} on {g['exchangesElsewhere']} | {apart(g)} | {'its own open data' if g['closedBy'].startswith('the') else 'its notice'} |" for g in rows]


def merge_gaps(old: list, d: dict) -> list:
    """One line a day, coin and exchange: the widest gap seen that day."""
    at = ((d.get("priceGaps") or {}).get("pricesReadAt") or "")[:10]
    rows = {(r["day_utc"], r["coin"], r["exchange"]): r for r in old}
    for g in gaps(d):
        r = {"day_utc": at, "coin": g["asset"], "exchange": g["exchange"], "price_usd": str(g["price"]), "median_elsewhere_usd": str(g["medianElsewhere"]), "exchanges_elsewhere": str(g["exchangesElsewhere"]), "gap_pct": str(g["gapPct"]), "closed_by": g["closedBy"]}
        k = (at, g["asset"], g["exchange"])
        if k not in rows or abs(float(r["gap_pct"])) > abs(float(rows[k]["gap_pct"])):
            rows[k] = r
    return sorted(rows.values(), key=lambda r: (r["day_utc"], abs(float(r["gap_pct"])), r["coin"]), reverse=True)


def few(items: list, n: int = 14) -> str:
    items = list(dict.fromkeys(items))
    return ", ".join(items[:n]) + (f" and {len(items) - n} more" if len(items) > n else "") or "none"


def by_exchange(d: dict) -> list:
    """One line an exchange: the coins closed there by its own data, or those its notices of the last 30 days closed with no word of reopening since."""
    coins, rows = closed_coins(d), []
    for x in (d.get("closedNow") or {}).get("exchanges", []):
        w, p = [[c["asset"] for c in coins if x["exchange"] in c[k]] for k in ("withdrawalsClosedOn", "depositsClosedOn")]
        rows.append((len(set(w) | set(p)), f"| {place(x['exchange'])} | {few(w)} | {few(p)} | its own open data, {day(x['readAt'][:16])} |"))
    seen = {x["exchange"] for x in (d.get("closedNow") or {}).get("exchanges", [])}
    left = [n for n in d["noResumeNoticeYet"] if n["exchange"] not in seen]
    for x in dict.fromkeys(n["exchange"] for n in left):
        mine = [n for n in left if n["exchange"] == x]
        w, p = [[md(subject(n)) for n in mine if n["suspended"] in ("both", "maintenance", side)] for side in ("withdrawals", "deposits")]
        rows.append((0, f"| {place(x)} | {few(w)} | {few(p)} | {len(mine)} notice{'s' if len(mine) != 1 else ''} without a word of reopening, the newest {day(max(n['publishedAt'] for n in mine)[:10])} |"))
    return ["| Exchange | Withdrawals closed | Deposits closed | How it is known |", "|---|---|---|---|"] + [r for _, r in sorted(rows, key=lambda r: -r[0])]


def readme(d: dict) -> str:
    live, coins, open_, again = d.get("closedNow"), closed_coins(d), d["noResumeNoticeYet"], d["resumed"]
    at = (live or {}).get("readAt") or d["updatedAt"]
    out = ["# Crypto deposits and withdrawals suspended right now, by exchange", ""]
    if live:
        w = {x["exchange"]: sum(x["exchange"] in c["withdrawalsClosedOn"] for c in coins) for x in live["exchanges"]}
        w = {x: n for x, n in w.items() if n}
        many = [c["asset"] for c in coins if len(c["withdrawalsClosedOn"]) >= 2][:8]
        shut = [x["exchange"] for x in live["exchanges"] if any(x["exchange"] in c["withdrawalsClosedOn"] + c["depositsClosedOn"] for c in coins)]
        out += [f"As of {day(at[:16])}, {len(coins)} coin{'s are' if len(coins) != 1 else ' is'} closed for withdrawal or deposit on {names(shut)}, by the exchanges' own data. Withdrawals are closed for "
                + names([f"{n} on {x}" for x, n in sorted(w.items(), key=lambda i: -i[1])]) + "."
                + (f" Closed on more than one of them: {names(many)}." if many else ""), ""]
    pages = (live or {}).get("statusPages") or []
    if pages:
        out += ["On their own status pages: " + "; ".join(f"{p['exchange']}: {md(p['title']).rstrip('.')} (since {day(p['since'][:10])})" for p in pages[:6]) + ".", ""]
    newest = list(dict.fromkeys(f"{subject(n)} ({n['exchange']}, {day(n['publishedAt'][:10])})" for n in open_))[:6]
    out += [f"Other exchanges say it in notices: {len(open_)} suspension notices of the last {d['windowDays']} days have no resume notice yet. The newest: {'; '.join(newest)}.", "",
            f"No exchange-wide stop is counted here, only coins and networks. Is a whole exchange down? See [exchange status]({SITE}/exchanges/status). The same list live, refreshed every 15 minutes: [{SITE.split('//')[1]}/notices/wallets/now]({SITE}/notices/wallets/now).", ""]
    if gaps(d):
        out += ["The price has come apart most where a wallet is closed: " + "; ".join(f"{g['asset']} on {g['exchange']}, {apart(g)} the other exchanges" for g in gaps(d)[:5]) + ". All of them are in the [table below](#where-the-price-has-come-apart).", ""]
    out += ["## By exchange", "", *by_exchange(d), ""]
    if gaps(d):
        out += ["## Where the price has come apart", "", "Prices on exchanges that have closed the coin's deposits or withdrawals, beside the median of the others; differences of 3% and more. While a wallet is closed nobody can carry the coin across, so such a gap can last and is no offer.", "", *gap_table(gaps(d)), ""]
    if pages:
        out += ["## On the exchanges' status pages now", "", "In the exchange's own words. Kraken and Coinbase report a closed coin or network there.", "", "| Since | Exchange | Incident | What it says |", "|---|---|---|---|"]
        out += [f"| {day(p['since'][:16])} | {md(p['exchange'])} | [{md(p['title'])}]({p['url']}) | {md(p['says'] or '')} |" for p in pages] + [""]
    if live:
        out += [f"## Coins closed right now ({len(coins)})", "", *coin_table(coins), ""]
    lately = ((live or {}).get("openedAgain") or {}).get("coins") or []
    if lately:
        out += ["## Open again lately, by the exchanges' own data", "", "| Open since | Exchange | Coin | What opened | Closed since |", "|---|---|---|---|---|"]
        out += [f"| {day(o['openSince'][:16])} | {place(o['exchange'])} | {link(o['asset'])} | {WHAT.get(o['opened'], o['opened'])} | {day(o['closedSince'][:16]) if o.get('closedSince') else 'before Dec 25, 2026'} |" for o in lately[:60]] + [""]
    out += [f"## Suspension notices without a resume notice ({len(open_)})", "", *notice_table(open_), ""]
    if again:
        out += [f"## Open again, last {d['windowDays']} days ({len(again)})", "", "| Opened | Exchange | Coin or network | Closed for | Exchange's notice |", "|---|---|---|---|---|"]
        out += [f"| {day(n['resumedAt'][:16])} | {md(n['exchange'])} | {md(subject(n))} | {hours(n['hoursBetween'])} | [{md(n['resume']['title'])}]({n['resume']['url']}) |" for n in again if n.get("resume")] + [""]
    if d["networkSupportEnded"]:
        out += ["## Networks an exchange stops supporting", "", "| Announced | Exchange | Network or coin | From | Exchange's notice |", "|---|---|---|---|---|"]
        out += [f"| {day(n['publishedAt'][:10])} | {md(n['exchange'])} | {md(subject(n))} | {day(n['effectiveAt'][:10]) if n.get('effectiveAt') else 'see the notice'} | [{md(n['title'])}]({n['url']}) |" for n in d["networkSupportEnded"]] + [""]
    out += ["## How to read it", "",
            f"- {names([x['exchange'] for x in live['exchanges']]) if live else 'Some exchanges'} publish the state of every coin openly, so for them the list is what the exchange itself shows. A coin counts as closed when every network of it is closed there; one closed network of several is not in the list.",
            "- Kraken, Coinbase, Bitstamp and a few more tell it on their status pages.",
            "- Binance, OKX, Bybit, MEXC and the others are followed by their notices. An exchange does not always announce that it has opened a coin again, so \"no resume notice yet\" does not prove that it is still closed.",
            "- Coins that wait for their delisting often stay closed for good.",
            "- Before you send anything, open the deposit or withdrawal page of the exchange. It always wins over this list.", "",
            "## Data", "",
            "- [data/closed-now.csv](data/closed-now.csv): one line a coin and exchange, what is closed there now",
            "- [data/price-gaps.csv](data/price-gaps.csv): the price beside a closed wallet, one line a day, coin and exchange: the widest gap of the day",
            "- [data/suspension-notices.csv](data/suspension-notices.csv): every suspension notice since this repository started, with the hour it was opened again when the exchange said so",
            f"- the same as JSON, no key needed: {API}", "",
            "`update.py` rebuilds everything every two hours.", "",
            "## See also", "",
            "- [crypto-delistings](https://github.com/cryptomarkets-cc/crypto-delistings): which coins exchanges are removing, and until when they can be withdrawn",
            "- [crypto-new-listings](https://github.com/cryptomarkets-cc/crypto-new-listings): which coins exchanges are listing now",
            "- [kucoin-mexc-transfer-rules](https://github.com/cryptomarkets-cc/kucoin-mexc-transfer-rules): which exchanges accept, hold or refuse transfers from KuCoin (EU ban) and MEXC (US order)",
            "- [korea-blocked-crypto-exchanges](https://github.com/cryptomarkets-cc/korea-blocked-crypto-exchanges): platforms Upbit and Bithumb may not deal with, and the exchanges they transfer to",
            "- [crypto-exchange-restricted-countries](https://github.com/cryptomarkets-cc/crypto-exchange-restricted-countries): which countries 41 exchanges say they do not serve, and who holds a MiCA licence in the EU",
            "- [crypto-alert-prompts](https://github.com/cryptomarkets-cc/crypto-alert-prompts): prompts that make ChatGPT, Claude or Gemini check the withdrawals of your coin every morning",
            f"- Waiting for a coin to open? [Pick it on the exchange's page]({SITE}/exchanges/withdrawals/kucoin) and get a free message when it does, in the browser or by e-mail",
            f"- [Free alerts]({SITE}/alerts) about your exchanges by e-mail or in the browser", "",
            f"{CREDIT}. The data is free to use with that visible link; the code is MIT. Not financial advice.", ""]
    return "\n".join(out)


def hours(h) -> str:
    return "" if h is None else f"{h} hour{'s' if h != 1 else ''}" if h < 48 else f"{round(h / 24)} days"


def row(n: dict, opened: str = "") -> dict:
    return {"published_utc": n["publishedAt"][:16] + "Z", "exchange": n["exchange"], "coin": n["asset"] or "", "network": n["network"] or "", "closed": n["suspended"],
            "takes_effect_utc": (n.get("effectiveAt") or "").replace(":00.000Z", "Z"), "opened_again_utc": opened, "title": n["title"], "notice": n["url"]}


def merge(old: list, d: dict) -> list:
    """One line a notice and coin. A known hour of opening is never lost."""
    new = [row(n) for n in d["noResumeNoticeYet"] + d["olderStatusUnknown"]]
    new += [row({**n, **n["suspension"]}, n["resumedAt"][:16] + "Z") for n in d["resumed"] if n.get("suspension")]
    key = lambda r: (r["notice"], r["coin"], r["network"])
    rows = {key(r): r for r in old}
    for r in new:
        rows[key(r)] = {**r, "opened_again_utc": r["opened_again_utc"] or rows.get(key(r), {}).get("opened_again_utc", "")}
    return sorted(rows.values(), key=lambda r: (r["published_utc"], r["notice"], r["coin"], r["network"]), reverse=True)


def write(path: Path, fields: list, rows: list) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    d = fetch()
    assert len(d["noResumeNoticeYet"]) + len(d["resumed"]) > 5, "the answer is too short, nothing is rewritten"
    old = list(csv.DictReader(NOTICES.open(encoding="utf-8"))) if NOTICES.exists() else []
    rows = merge(old, d)
    write(NOTICES, FIELDS, rows)
    at = ((d.get("closedNow") or {}).get("readAt") or "")[:16]
    now = [{"coin": c["asset"], "exchange": x, "withdrawals": "closed" if x in c["withdrawalsClosedOn"] else "open", "deposits": "closed" if x in c["depositsClosedOn"] else "open", "read_utc": at + "Z"}
           for c in closed_coins(d) for x in sorted(set(c["withdrawalsClosedOn"]) | set(c["depositsClosedOn"]))]
    if gaps(d) or GAPS.exists():
        write(GAPS, GAP_FIELDS, merge_gaps(list(csv.DictReader(GAPS.open(encoding="utf-8"))) if GAPS.exists() else [], d))
    write(CLOSED, ["coin", "exchange", "withdrawals", "deposits", "read_utc"], now)
    (HERE / "README.md").write_text(readme(d), encoding="utf-8")
    print(len(rows), "notices,", len(now), "closed now", Counter(r["exchange"] for r in now))


if __name__ == "__main__":
    main()
