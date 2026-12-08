"""Run every request through the web adapter, the agent adapter and the direct-repository tool.

Author: Sandeep Belgavi. Prints one row per request and the tool inventory findings.
"""
import json
from pathlib import Path

from app import (ChangeDeliveryAddress, DeliveryArea, OrderRepository, Session, direct_repository_tool,
                 inventory, update_shipping_address_tool, web_change_address)

DATA = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))


def fresh():
    orders, events = OrderRepository(DATA["orders"]), []
    return orders, events, ChangeDeliveryAddress(orders, DeliveryArea(DATA["area"]), events)


def compare() -> list[dict]:
    rows = []
    for r in DATA["requests"]:
        _, _, uc = fresh()
        status, web = web_change_address({"order_id": r["order_id"], "address": r["address"]}, Session(r["customer"]), uc)
        _, events, uc = fresh()
        tool = update_shipping_address_tool({"order_id": r["order_id"], "address": r["address"]},
                                            Session(r["customer"], "CASE-4410"), uc)
        orders, _, _ = fresh()
        try:
            direct = direct_repository_tool({"order_id": r["order_id"], "address": r["address"]}, Session(r["customer"]), orders)
        except KeyError:
            direct = {"ok": False, "error": "KeyError"}
        rows.append({"request": r["name"], "web_status": status, "web": web.get("error", "ok"),
                     "agent": tool.get("error", "ok"), "direct_repository": direct.get("error", "ok"),
                     "agent_events": events})
    return rows


if __name__ == "__main__":
    print(json.dumps({"rows": compare(), "inventory": inventory(DATA["registry"])}, indent=2))
