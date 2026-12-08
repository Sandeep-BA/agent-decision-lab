# tool_service_port

**Author: Sandeep Belgavi**

Companion to the guide *Route Agent Tools Through the Same Application Services as Your UI* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_tools_application_service_port.html).

One use case, `ChangeDeliveryAddress`, holds every rule for changing the address of a Belgavi's Book Store order:
the order must belong to the customer, must not have shipped, and the new address must be in the delivery area.
Two driving adapters call it: a web adapter that takes the customer from the login, and an agent tool adapter that
takes the customer and case from the help-desk session, never from model arguments. A third "tool" writes the
repository directly, to show what skipping the use case does.

- `app.py`: the use case, in-memory repository, both adapters, the direct-repository anti-pattern and `inventory`,
  which flags registry entries whose target is not an approved application service.
- `fixtures.json`: three synthetic orders, five requests and a four-tool registry.
- `demo.py`: runs every request through all three paths. `expected_output.json` is its output.
- `test_app.py`: contract tests that the web and agent adapters agree on every request.

## Prerequisites

Python 3.11 or newer, standard library only. Tested with Python 3.13. No model is called.

## Run

```
python demo.py
python -m unittest -v
```

| Request | Web | Agent tool | Direct repository |
| --- | --- | --- | --- |
| own order, covered | 200 ok | ok | ok |
| own order, shipped | 409 already_shipped | already_shipped | ok (rule skipped) |
| other customer's order | 404 order_not_found | order_not_found | ok (rule skipped) |
| outside area | 422 outside_delivery_area | outside_delivery_area | ok (rule skipped) |
| unknown order | 404 order_not_found | order_not_found | KeyError |

The inventory flags `set_order_address_row` (a repository method) and `refund_override` (an admin endpoint).

## Limitations

- In-memory repository; no transactions, outbox or idempotency keys, which a real use case would own too.
- The registry format (`kind:target`) is invented for the example; adapt `inventory` to how your tools are registered.
- No model is involved: the point is that whatever the model chooses, the same rules decide.
