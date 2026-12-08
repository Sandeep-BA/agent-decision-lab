"""Ports and adapters for agent tools: one use case, two driving adapters, one inventory check.

Author: Sandeep Belgavi. Synthetic and offline. The use case `ChangeDeliveryAddress` holds every
rule (ownership, state, delivery area, audit event). The web adapter and the agent tool adapter
only translate inputs and outputs. `inventory` walks a tool registry and flags tools whose target
is not an approved application service, such as a repository method.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Actor:
    kind: str            # "customer", "staff" or "agent"
    on_behalf_of: str    # customer id the request is for
    case_id: str = ""


class OrderRepository:
    def __init__(self, rows: dict):
        self.rows = {k: dict(v) for k, v in rows.items()}

    def get(self, order_id):
        row = self.rows.get(order_id)
        return dict(row) if row else None

    def set_address(self, order_id, address):
        self.rows[order_id]["address"] = address


class DeliveryArea:
    def __init__(self, postcodes):
        self.postcodes = set(postcodes)

    def covers(self, address: str) -> bool:
        return address.rsplit(" ", 1)[-1] in self.postcodes


class ChangeDeliveryAddress:
    def __init__(self, orders, area, events):
        self.orders, self.area, self.events = orders, area, events

    def __call__(self, actor: Actor, order_id: str, address: str) -> dict:
        order = self.orders.get(order_id)
        if order is None or order["customer"] != actor.on_behalf_of:
            return {"ok": False, "error": "order_not_found"}
        if order["status"] in ("shipped", "delivered"):
            return {"ok": False, "error": "already_shipped"}
        if not self.area.covers(address):
            return {"ok": False, "error": "outside_delivery_area"}
        self.orders.set_address(order_id, address)
        self.events.append({"type": "AddressChanged", "order": order_id, "by": actor.kind, "case": actor.case_id})
        return {"ok": True}


@dataclass
class Session:
    customer_id: str
    case_id: str = ""


def web_change_address(form: dict, login: Session, use_case) -> tuple[int, dict]:
    """Web adapter: the customer is the logged-in user; HTTP status from the use-case result."""
    result = use_case(Actor("customer", login.customer_id), form["order_id"], form["address"])
    status = 200 if result["ok"] else {"order_not_found": 404, "already_shipped": 409}.get(result["error"], 422)
    return status, result


def update_shipping_address_tool(args: dict, session: Session, use_case) -> dict:
    """Agent adapter: the actor comes from the help-desk session, never from model arguments."""
    actor = Actor("agent", session.customer_id, session.case_id)
    result = use_case(actor, args["order_id"], args["address"])
    return result if result["ok"] else {"ok": False, "error": result["error"],
                                        "hint": "Tell the customer; do not retry with another order."}


def direct_repository_tool(args: dict, session: Session, orders: OrderRepository) -> dict:
    """The anti-pattern the guide warns about: writes the row and skips every rule."""
    orders.set_address(args["order_id"], args["address"])
    return {"ok": True}


APPROVED_SERVICES = {"ChangeDeliveryAddress", "GetOrderStatus", "StartReturn"}


def inventory(registry: list[dict]) -> list[str]:
    """Flag tools whose target is not an approved application service."""
    findings = []
    for tool in registry:
        kind, target = tool["target"].split(":", 1)
        if kind != "service" or target not in APPROVED_SERVICES:
            findings.append(f"{tool['name']}: calls {tool['target']}, not an approved application service")
    return findings
