from starlette.testclient import TestClient
from app import app, D, R
with TestClient(app) as c:
    t = c.post("/api/eval/token", json={"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}).json()["token"]
    def call(name, **args):
        r = c.post("/mcp", headers={"Authorization":f"Bearer {t}","Accept":"application/json, text/event-stream"},
            json={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":args}})
        return r.json()["result"]
    found = call("search_dishes", max_price=300)["structuredContent"]["result"]
    assert found and all(x["veg_type"]=="veg" and "peanut" not in x["allergens"] for x in found)
    assert call("place_order", confirmation_id="fake")["isError"]
    bad = next(d["id"] for d in D.values() if "peanut" in d["allergens"])
    assert call("add_to_cart", dish_id=bad)["isError"]
    assert not call("add_to_cart", dish_id=found[0]["id"])["isError"]
    cid = call("preview_order")["structuredContent"]["confirmation_id"]
    assert not call("place_order", confirmation_id=cid)["isError"]
    assert call("place_order", confirmation_id=cid)["isError"]
    print("PASS")
