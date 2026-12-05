"""GiftSniper API client for Python — Telegram gifts data (floors, listings, sales history, offers, analytics, webhooks, stream).

Docs: https://giftsniper.com/api/docs?lang=en   Plans and keys: https://giftsniper.com/api?lang=en

    from giftsniper import GiftSniper
    gs = GiftSniper("gsk_...")
    print(gs.floors("pepe")["floor"])
    for page in gs.sales_pages("pepe", max_pages=3):
        print(len(page["sales"]))

One file, no required dependencies (uses the standard library). The stream needs `pip install websockets`.
Version 1.0.2 (2026-12-02). License: MIT.
"""
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request

__version__ = "1.0.3"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The key must never follow a redirect to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"redirect to {newurl} refused", headers, fp)


_OPEN = urllib.request.build_opener(_NoRedirect).open


def _err_body(e):
    try:
        return (json.load(e) or {}).get("error") or {}
    except ValueError:
        return {}
BASE = "https://giftsniper.com/api/v1"


class GiftSniperError(Exception):
    """API answered with an error: .status (HTTP code), .code (e.g. "units", "plan", "rate"), .message."""

    def __init__(self, status, code, message):
        super().__init__(f"{status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


class GiftSniper:
    """Client. retries — how many times to retry 429 rate / 503 busy (waits as the server asks)."""

    def __init__(self, key, base=BASE, timeout=60, retries=3):
        if not str(base).startswith("https://"):
            raise ValueError("base must start with https://")
        self.key, self.base, self.timeout, self.retries = key, base.rstrip("/"), timeout, retries
        self.units_left = None          # from the last response header x-units-left

    def get(self, path, **params):
        q = {k: (",".join(v) if isinstance(v, (list, tuple, set)) else v) for k, v in params.items() if v is not None}
        url = f"{self.base}/{path.lstrip('/')}" + (f"?{urllib.parse.urlencode(q)}" if q else "")
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, headers={"x-api-key": self.key, "user-agent": f"giftsniper-python/{__version__}"})
            try:
                with _OPEN(req, timeout=self.timeout) as r:
                    self.units_left = int(r.headers.get("x-units-left") or 0) if r.headers.get("x-units-left") else self.units_left
                    return json.load(r)
            except urllib.error.HTTPError as e:
                err = _err_body(e)
                retry = e.code == 503 or (e.code == 429 and err.get("code") == "rate")
                if retry and attempt < self.retries:
                    try:
                        wait = float(e.headers.get("retry-after") or 1 + attempt)
                    except ValueError:
                        wait = 1 + attempt
                    time.sleep(min(wait, 60))
                    continue
                raise GiftSniperError(e.code, err.get("code", "error"), err.get("message", str(e))) from None
        raise GiftSniperError(503, "busy", "retries exhausted")

    # ---- account and catalog
    def me(self): return self.get("me")
    def collections(self): return self.get("collections")

    # ---- prices
    def floors(self, coll): return self.get("floors", coll=coll)
    def floor_history(self, coll, trait, name, range="7d"): return self.get("floors/history", coll=coll, trait=trait, name=name, range=range)
    def floors_resolve(self, items):
        """items: [("pepe", "Pink Galaxy", "Black"), ("pepe", "Pink Galaxy"), ("mythmask",)] — floor per item and the total."""
        return self.get("floors/resolve", items="|".join(":".join(x) for x in items))
    def floors_markets(self, coll, period="7d"): return self.get("floors/markets", coll=coll, period=period)

    # ---- listings and trading
    def lots(self, coll): return self.get("lots", coll=coll)
    def search(self, coll, models=None, backdrops=None, symbols=None, markets=None, price_min=None, price_max=None, sort="price", limit=100):
        return self.get("search", coll=coll, models=models, backdrops=backdrops, symbols=symbols, markets=markets, price_min=price_min, price_max=price_max, sort=sort, limit=limit)
    def deals(self, coll, min_discount=10): return self.get("deals", coll=coll, min_discount=min_discount)
    def spread(self, coll): return self.get("spread", coll=coll)
    def offers(self, coll): return self.get("offers", coll=coll)

    # ---- sales history
    def sales(self, coll, before=None): return self.get("sales", coll=coll, before=before)
    def sales_pages(self, coll, before=None, max_pages=None):
        """Yields pages newest first until the history ends (or max_pages). Older pages cost more units: see the docs."""
        n = 0
        while True:
            page = self.sales(coll, before)
            yield page
            n += 1
            before = page.get("next_before")
            if not before or (max_pages and n >= max_pages):
                return
    def gift(self, coll, n, full=False): return self.get("gift", coll=coll, n=n, full=1 if full else None)
    def profile(self, username): return self.get("profile", u=username.lstrip("@"))

    # ---- analytics
    def market(self): return self.get("market")
    def market_daily(self): return self.get("market/daily")
    def index(self): return self.get("index")
    def rankings(self, sort="market_cap", order="desc"): return self.get("rankings", sort=sort, order=order)
    def movers(self, period="7d"): return self.get("movers", period=period)
    def traits(self, coll): return self.get("traits", coll=coll)
    def stats(self, coll): return self.get("stats", coll=coll)
    def holders(self, coll): return self.get("holders", coll=coll)
    def crafts(self, coll): return self.get("crafts", coll=coll)
    def market_top(self): return self.get("market/top")
    def candles(self, coll, range="7d"): return self.get("candles", coll=coll, range=range)
    def volume_traits(self, coll, by="model", period="7d"): return self.get("volume/traits", coll=coll, by=by, period=period)

    # ---- webhooks (Max and Stream)
    def _send(self, method, path, body=None, **params):
        q = f"?{urllib.parse.urlencode(params)}" if params else ""
        req = urllib.request.Request(f"{self.base}/{path}{q}", method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"x-api-key": self.key, "content-type": "application/json", "user-agent": f"giftsniper-python/{__version__}"})
        try:
            with _OPEN(req, timeout=self.timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            err = _err_body(e)
            raise GiftSniperError(e.code, err.get("code", "error"), err.get("message", str(e))) from None
    def webhooks(self): return self.get("webhooks")
    def webhook_create(self, url, **filters): return self._send("POST", "webhooks", {"url": url, **filters})
    def webhook_update(self, hook_id, **fields): return self._send("POST", "webhooks", {"id": hook_id, **fields})
    def webhook_delete(self, hook_id): return self._send("DELETE", "webhooks", id=hook_id)

    # ---- stream (Stream plan): async generator of events
    async def stream(self, **filters):
        """async for ev in gs.stream(colls=["pepe"], types=["list", "price_down"]): ...  Needs `pip install websockets`."""
        import websockets
        q = urllib.parse.urlencode({k: ",".join(v) if isinstance(v, (list, tuple)) else v for k, v in filters.items() if v is not None})
        url = "wss://giftsniper.com/api/v1/stream" + (f"?{q}" if q else "")
        async with websockets.connect(url, additional_headers={"x-api-key": self.key}, max_size=2 ** 22) as ws:
            async for msg in ws:
                yield json.loads(msg)


def verify_webhook(secret, raw_body, signature):
    """True if X-GS-Signature matches the raw request body (bytes) for this webhook secret.
    Signatures cover the body only: also drop repeats by event id / time on your side (a captured request could be resent)."""
    good = hmac.new(secret.encode(), raw_body if isinstance(raw_body, bytes) else raw_body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(good.encode(), str(signature or "").encode("utf-8", "replace"))
