"""Measure what the full tool catalogue costs per turn and what on-demand loading costs instead. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)

Token counts are o200k_base counts of the JSON text of each definition (tiktoken). Providers wrap tool
definitions in their own formats and add their own instructions, so use the provider's token counting
endpoint for billing-grade numbers; this example measures the relative size of the two designs.
"""
import json

import tiktoken

import catalog

ENC = tiktoken.get_encoding('o200k_base')

# Synthetic requests a help-desk agent receives, written in customer words, with the tool a reviewer chose.
REQUESTS = [
    ('Where is the parcel for order BB-2210, the courier page has not moved', 'deliveries_get'),
    ('How many returns did we accept last week, per day', 'returns_summary'),
    ('Add a private remark to the refund for BB-2210 that the box was crushed', 'refunds_note'),
    ('Is the second edition of the cookbook in stock at the Belgavi shop', 'inventory_get'),
    ('What did the customer change on their account recently', 'customers_history'),
    ('Show the balance left on gift card GC-1182', 'gift_cards_get'),
    ('Give me a CSV of business invoices for October', 'invoices_export'),
    ('Which author readings are planned at the shop next month', 'events_search'),
    ('Raise the points of member Jenya by 200 after the survey', 'loyalty_update'),
    ('Find reviews of ISBN 978-0-00-000001-1 that are still open', 'reviews_search'),
    ('Open a return for the damaged hardback in order BB-2210', 'returns_create'),
    ('Look up the publisher that supplies this ISBN', 'suppliers_search'),
    ('Who changed the stock count for this title and when', 'inventory_history'),
    ('Record a refund against order BB-2290 for the missing volume', 'refunds_create'),
    ('Update the delivery address on the parcel before it ships', 'deliveries_update'),
    ('List the titles on Tanishka wishlist', 'wishlists_get'),
    ('Daily totals of refunds for November', 'refunds_summary'),
    ('Change the metadata of the paperback edition, the page count is wrong', 'catalogue_update'),
    ('Search open help-desk cases for customer C-118', 'cases_search'),
    ('Create a shop event for an author reading on Saturday', 'events_create'),
]


def tokens(obj):
    return len(ENC.encode(json.dumps(obj, separators=(',', ':'))))


def main():
    search = catalog.Search(catalog.CATALOG)
    tuned = catalog.Search(catalog.CATALOG, with_keywords=True)
    per_tool = {t['name']: tokens(t) for t in catalog.CATALOG}
    full = sum(per_tool.values())
    always = sum(per_tool[n] for n in catalog.ALWAYS_ON) + tokens(catalog.SEARCH_TOOL)
    recall, misses = {}, {}
    for label, engine in (('plain', search), ('with_keywords', tuned)):
        hits = {1: 0, 3: 0, 5: 0}
        misses[label] = []
        for text, target in REQUESTS:
            ranked = engine.rank(text, 5)
            for k in hits:
                hits[k] += target in ranked[:k]
            if target not in ranked[:5]:
                misses[label].append({'request': text, 'expected': target, 'top5': ranked})
        recall[label] = {f'top_{k}': f'{v}/{len(REQUESTS)}' for k, v in hits.items()}
    # A 12-turn conversation that needs four tools outside the always-on set, each loaded once by search_tools
    # (k=5) and kept in the request from then on.
    turns, loaded_at = 12, {2: 'deliveries_get', 4: 'returns_create', 7: 'refunds_create', 9: 'loyalty_update'}
    on_demand_total, loaded = 0, []
    for turn in range(1, turns + 1):
        if turn in loaded_at:
            loaded.extend(tuned.rank(loaded_at[turn].replace('_', ' '), 5))
        on_demand_total += always + sum(per_tool[n] for n in set(loaded))
    cache = cache_model(per_tool, full, always, tuned, turns, loaded_at)
    return {
        'catalog_tools': len(catalog.CATALOG),
        'catalog_tokens_per_request': full,
        'mean_tokens_per_definition': round(full / len(per_tool), 1),
        'always_on_tools': catalog.ALWAYS_ON + ['search_tools'],
        'always_on_tokens_per_request': always,
        'search_recall': recall,
        'search_misses_top5': misses,
        'conversation_12_turns': {'full_catalog_tokens': full * turns, 'on_demand_tokens': on_demand_total,
                                  'definitions_loaded': len(set(loaded))},
        'prefix_cache_model': cache,
    }


# A simple model of prefix caching: each request is the system prompt, then the tools section, then the conversation.
# A request can reuse the longest prefix that is identical to the previous request; everything after the first
# difference is processed again. Real providers add minimum cacheable lengths, explicit breakpoints and expiry, so
# this measures where a design changes the prefix, not a provider's bill.
SYSTEM_TOKENS, TURN_TOKENS = 600, 350
DESIGNS = ('full_catalog', 'deferred_appended_inline', 'client_rebuilds_tools_section')


def cache_model(per_tool, full, always, search, turns, loaded_at):
    out = {}
    for design in DESIGNS:
        loaded, history, prev, ctx_total, unc_total, rows = [], 0, None, 0, 0, []
        for turn in range(1, turns + 1):
            new_defs = []
            if turn in loaded_at:
                new_defs = [n for n in search.rank(loaded_at[turn].replace('_', ' '), 5) if n not in loaded]
                loaded.extend(new_defs)
            added = sum(per_tool[n] for n in new_defs)
            if design == 'full_catalog':
                tools = full
                history += TURN_TOKENS
            elif design == 'deferred_appended_inline':
                tools = always
                history += TURN_TOKENS + added      # definitions enter the conversation where they were found
            else:
                tools = always + sum(per_tool[n] for n in loaded)   # definitions inserted into the tools section
                history += TURN_TOKENS
            context = SYSTEM_TOKENS + tools + history
            if prev is None:
                uncached = context
            elif tools != prev['tools']:
                uncached = context - SYSTEM_TOKENS          # the tools section changed: everything after it is new
            else:
                uncached = context - prev['context']        # only what was appended since the last request
            prev = {'tools': tools, 'context': context}
            ctx_total += context
            unc_total += uncached
            rows.append({'turn': turn, 'definitions_added': len(new_defs), 'context_tokens': context, 'uncached_tokens': uncached})
        out[design] = {'context_tokens_total': ctx_total, 'uncached_tokens_total': unc_total,
                       'uncached_after_turn_1': unc_total - rows[0]['uncached_tokens'], 'final_context_tokens': rows[-1]['context_tokens'],
                       'rows': rows}
    out['assumptions'] = {'system_tokens': SYSTEM_TOKENS, 'conversation_tokens_per_turn': TURN_TOKENS,
                          'loads_at_turns': sorted(loaded_at), 'search_k': 5}
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
