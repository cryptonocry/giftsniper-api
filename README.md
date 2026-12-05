# GiftSniper API — Telegram gifts data

Data on Telegram NFT gifts (collectible gifts) from **Portals, MRKT, the Telegram official market, Fragment, Getgems** and **Tonnel** (sales history; Tonnel closed on 25 Nov 2026), plus **on-chain** listings and sales read straight from the TON blockchain seconds after the block, in one REST API, an MCP server for AI assistants and a one-file Python client.

- Plans and prices: https://giftsniper.com/api?lang=en
- Documentation (public, no payment needed to read): https://giftsniper.com/api/docs?lang=en
- What's new: https://giftsniper.com/api/docs?lang=en#changes
- OpenAPI spec: https://giftsniper.com/api/openapi.json
- MCP server: `https://giftsniper.com/api/mcp` (Streamable HTTP)
- Website: https://giftsniper.com

Overview with a first request, plans and FAQ: https://giftsniper.com/api/telegram-gifts-api?lang=en

## What the data includes

- **Collections**: supply, listed, floors, sales and volume.
- **Floors** by market, model, backdrop and symbol, plus hourly floor history of each trait.
- **Sales history** since January 2025 (Telegram market since October 2026), per collection and per gift.
- **Listings** on all five live markets, with listing time and last price change.
- **Offers** for collections and traits (Portals, MRKT, Getgems).
- **Market fees** (`/fees`): sale commission, gift withdrawal fee and minimum price from Portals, MRKT and the Telegram market's own settings; Getgems, Fragment and Telegram sales through a TON wallet measured from real blockchain sales, every 30 minutes.
- **Trading**: listing search across markets with the cheapest on each, deals below the next listing, cross-market spread, floors for a whole portfolio in one request.
- **Light analytics** (every plan): the whole market, market index, sales by day and month, top sales of the day, collection rankings with liquidity metrics, floor movers, traits with rarity, collection statistics, holders and their distribution, crafts and burns by day.
- **Pro analytics**: price candles, each market's floor over time, volume by model and backdrop, a person's gifts by @username with their value.
- **Webhooks** and a **WebSocket event stream**: new listings, price changes, sales and delistings.

## Plans (per month, paid in TON on the site, the key is issued at once)

| Plan | Price | Units | Requests per second |
|---|---|---|---|
| Trial (3 days) | $3 | 15,000 | 1 |
| Max trial (1 day, webhooks) | $3.50 | 20,000 | 55 |
| Stream trial (1 day, WebSocket stream and webhooks) | $7 | 30,000 | 75 |
| Basic | $15 | 60,000 | 6 |
| Pro | $50 | 400,000 | 32 |
| Max | $100 | 1,200,000 | 55 |
| Stream | $200 | 3,000,000 | 75 |

Daily limits for each plan are listed before purchase: https://giftsniper.com/api?lang=en#limits. Extra units: 50,000 for $10 (Basic), $5 (Pro), $3.50 (Max), $2.50 (Stream).

## Quick start

```bash
pip install giftsniper
```

```bash
curl -H "x-api-key: YOUR_KEY" "https://giftsniper.com/api/v1/floors?coll=pepe"
```

```python
from giftsniper import GiftSniper

gs = GiftSniper("YOUR_KEY")
print(gs.floors("pepe")["floor"])
print(gs.deals("durovscap", min_discount=15)["deals"][:3])
print(gs.holders("pepe")["top_10_share_pct"])
```

`giftsniper.py` is one file with no required dependencies (the event stream needs `pip install websockets`). The same file is served at https://giftsniper.com/vendor/giftsniper-1.0.2.py.

## MCP (Claude, ChatGPT, Cursor and other assistants)

Claude Code:

```bash
claude mcp add --transport http giftsniper https://giftsniper.com/api/mcp --header "Authorization: Bearer YOUR_KEY"
```

Cursor, Claude Desktop and others:

```json
{
  "mcpServers": {
    "giftsniper": {
      "url": "https://giftsniper.com/api/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

Every API request except webhooks and the stream is available as a tool. Units are spent as for normal requests.

## Data usage

Collecting data from giftsniper.com pages with programs (scraping), including through proxies, many accounts or bypassing protection, is not allowed. Apps, bots and AI services should use this API. Credit "Data by GiftSniper" with a link is welcome but not required. Full terms: https://giftsniper.com/api/docs?lang=en#terms

Support: [@giftsniper_contact](https://t.me/giftsniper_contact) in Telegram.

---

## По-русски

API подарков Telegram (NFT-подарки, гифты) с Portals, MRKT, маркета Telegram, Fragment, Getgems, Tonnel и блокчейна TON (on-chain: лоты и продажи прямо из блокчейна через секунды после блока): коллекции, флоры, история продаж, лоты, офферы, комиссии маркетов, торговые запросы, аналитика, webhooks и поток событий. Сервер MCP для ИИ-помощников и клиент на Python.

Тарифы и цены: https://giftsniper.com/api — документация открыта всем: https://giftsniper.com/api/docs

## License

The Python client (`giftsniper.py`) is MIT-licensed. The data is provided under the terms above.
