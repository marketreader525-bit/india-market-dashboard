import json
from datetime import datetime, timezone, timedelta
import xml.etree.ElementTree as ET
import urllib.request
import yfinance as yf

IST = timezone(timedelta(hours=5, minutes=30))

INDICES = {
    "BSE Sensex": "^BSESN",
    "Nifty 50": "^NSEI",
    "Nifty Bank": "^NSEBANK",
    "India VIX": "^INDIAVIX",
    "Nifty Midcap 100": "^CNXMID",
    "Nifty Smallcap 100": "^CNXSC",
}

SECTORS = {
    "Nifty PSU Bank": "^CNXPSUBANK",
    "Nifty Metal": "^CNXMETAL",
    "Nifty Pharma": "^CNXPHARMA",
    "Nifty Bank": "^NSEBANK",
    "Nifty Auto": "^CNXAUTO",
    "Nifty IT": "^CNXIT",
    "Nifty FMCG": "^CNXFMCG",
}

GLOBAL_PEERS = {
    "Kospi (SK)": "^KS11",
    "Nikkei 225": "^N225",
    "Hang Seng": "^HSI",
    "FTSE 100": "^FTSE",
    "S&P 500": "^GSPC",
}

MACRO = {
    "Brent Crude Oil": "BZ=F",
    "USD / INR": "INR=X",
    "US 10Y Treasury Yield": "^TNX",
    "Gold Futures": "GC=F",
}

RSS_FEEDS = [
    ("Economic Times Markets", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
    ("LiveMint Markets", "https://www.livemint.com/rss/markets"),
]


def fetch_quote(ticker: str):
    """Fetch latest close, previous close, point change, % change, and intraday range."""
    try:
        hist = yf.Ticker(ticker).history(period="5d")
        if hist.empty or len(hist) < 2:
            return None
        latest = hist.iloc[-1]
        prev = hist.iloc[-2]
        close = float(latest["Close"])
        prev_close = float(prev["Close"])
        pts = close - prev_close
        pct = (pts / prev_close) * 100 if prev_close else 0.0
        return {
            "close": round(close, 2),
            "pts": round(pts, 2),
            "pct": round(pct, 2),
            "low": round(float(latest["Low"]), 2),
            "high": round(float(latest["High"]), 2),
            "date": hist.index[-1].strftime("%Y-%m-%d"),
        }
    except Exception as exc:
        print(f"Warning: failed to fetch {ticker}: {exc}")
        return None


def fetch_group(mapping: dict):
    results = []
    for name, symbol in mapping.items():
        q = fetch_quote(symbol)
        if q:
            results.append({"name": name, "symbol": symbol, **q})
    return results


def fetch_news(limit_per_feed: int = 8):
    items = []
    headers = {"User-Agent": "Mozilla/5.0"}
    for source, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for item in root.findall(".//item")[:limit_per_feed]:
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub_date = (item.findtext("pubDate") or "").strip()
                if title:
                    items.append({
                        "source": source,
                        "title": title,
                        "link": link,
                        "published": pub_date,
                    })
        except Exception as exc:
            print(f"Warning: failed to fetch RSS {source}: {exc}")
    return items


def main():
    now_ist = datetime.now(IST)
    payload = {
        "updated_at_ist": now_ist.strftime("%A, %B %d, %Y • %I:%M %p IST"),
        "indices": fetch_group(INDICES),
        "sectors": fetch_group(SECTORS),
        "global": fetch_group(GLOBAL_PEERS),
        "macro": fetch_group(MACRO),
        "news": fetch_news(),
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Successfully wrote data.json at {payload['updated_at_ist']}")


if __name__ == "__main__":
    main()