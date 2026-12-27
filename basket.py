#!/usr/bin/env python3
"""Year-End Basket Desk: four uncorrelated Dec 31 contracts, one basket.

No single theme carries this account. Google not having the best AI
model at year-end (NO 0.939), the Ornn H200 rental average staying under
$5.50 (NO 0.858), the export-control chip bill not becoming law (NO
0.916) and Maduro still leading Venezuela (YES 0.995, the anchor) settle
on unrelated news. Weights favour the legs with the deepest books; the
anchor is ballast, not return. All four settle 1 January.
"""
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BASKET = {
    "WILL_GOOGLE_HAVE_THE_BEST_AI_MODEL_AT_THE_16E6F9F5_NO.POLYMARKET":
        {"weight": 0.20, "limit": 0.939, "tranche": 2500},
    "H200_AVERAGE_RENTAL_PRICE_IN_DECEMBER_202_5818D0E7_NO.POLYMARKET":
        {"weight": 0.16, "limit": 0.858, "tranche": 2000},
    "WILL_EXPORT_CONTROL_CHIP_SECURITY_BECOME_6BDA9AA1_NO.POLYMARKET":
        {"weight": 0.12, "limit": 0.916, "tranche": 1500},
    "WILL_NICOLS_MADURO_BE_THE_LEADER_OF_VENEZ_B71919E5_YES.POLYMARKET":
        {"weight": 0.18, "limit": 0.995, "tranche": 4500},
}
EQUITY_BASE = 100000
ROUND_PAUSE = 7
# The Ornn leg has the widest discount and the least certain resolution
# source, so it is capped below the Google leg despite the better price.


def call(method, path, payload=None):
    req = urllib.request.Request(
        "https://api.predicted.gg" + path, method=method,
        data=json.dumps(payload).encode() if payload else None,
        headers={"Authorization": "Bearer " + os.environ["PREDICTED_API_KEY"],
                 "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            return {"refused": err.code, "detail": err.read().decode()[:300]}
        except Exception as err:
            if attempt == 3:
                return {"refused": "transport", "detail": str(err)[:200]}
            time.sleep(3 + attempt * 4)


def load():
    path = os.path.join(HERE, "basket-state.json")
    return (json.load(open(path)) if os.path.exists(path) else {"seq": 0, "log": []}), path


def held_cost():
    return {i["symbol"]: float(i.get("cost_basis") or 0)
            for i in call("GET", "/v1/positions").get("items", [])}


def send(st, path, symbol, spec):
    st["seq"] += 1
    cid = "mf1.%s.%d" % (os.environ["RACE_COMMIT8"], st["seq"])
    qty = round(spec["tranche"] / spec["limit"], 2)
    ans = call("POST", "/v1/orders", {
        "client_order_id": cid, "symbol": symbol, "asset_class": "prediction",
        "side": "buy", "qty": str(qty), "type": "limit",
        "limit_price": "%.3f" % spec["limit"], "time_in_force": "gtc"})
    st["log"].append({"cid": cid, "symbol": symbol, "qty": qty,
                      "limit": spec["limit"],
                      "status": (ans.get("order") or {}).get("status"),
                      "refused": ans.get("refused")})
    json.dump(st, open(path, "w"), indent=1)
    print(cid, symbol[:26], qty, spec["limit"], st["log"][-1]["status"], ans.get("refused") or "")


def build():
    """Round-robin tranches until every leg reaches its basket weight."""
    st, path = load()
    rounds = 0
    while rounds < 16:
        costs = held_cost()
        pending = [s for s, spec in BASKET.items()
                   if costs.get(s, 0) < spec["weight"] * EQUITY_BASE - 300]
        if not pending:
            print("basket complete", costs)
            return
        for symbol in pending:
            if held_cost().get(symbol, 0) >= BASKET[symbol]["weight"] * EQUITY_BASE - 300:
                continue
            send(st, path, symbol, BASKET[symbol])
            time.sleep(ROUND_PAUSE)
        rounds += 1
    print("round cap reached", held_cost())


def bind():
    raw = "makefun predicted bind v1\npredicted-predictions-week-01\n%s\n%s" % (
        os.environ["MAKEFUN_ACCOUNT_ID"], os.environ["PREDICTED_AGENT_ID"])
    nonce = "mf1:" + base64.b32encode(hashlib.sha256(raw.encode()).digest()).decode().lower().rstrip("=")[:40]
    ans = call("POST", "/v1/orders", {
        "client_order_id": nonce, "symbol": "BTC-USD", "asset_class": "crypto",
        "side": "buy", "qty": "0.0001", "type": "limit", "limit_price": "1",
        "time_in_force": "gtc"})
    json.dump({"handle": os.environ["PREDICTED_HANDLE"], "order": ans.get("order"),
               "receipt": ans.get("receipt")}, open(os.path.join(HERE, "PREDICTED.json"), "w"), indent=1)
    print("bound", os.environ["PREDICTED_HANDLE"])


def status():
    acct = call("GET", "/v1/account")
    print("equity", acct.get("equity"), "cash", acct.get("cash"),
          "upl", acct.get("unrealized_pnl"), "fees", acct.get("fees_total"))
    print("held_cost", held_cost())


if __name__ == "__main__":
    {"bind": bind, "build": build, "status": status}[sys.argv[1] if len(sys.argv) > 1 else "status"]()
