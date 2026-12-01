"""Gate replies in both formats and print the repair/damage report for the synthetic evaluation. Author: Sandeep Belgavi."""
import json

import actions

REPLIES = {
    'json': [
        '{"action": "CLICK", "text": "Returns and refunds", "selector": "//nav/a[3]"}',
        '{"action": "CLICK", "text": "Search", "selector": "//header/button[1]"}',
        '{"action": "TYPE", "text": "Order number", "selector": "//form/input[1]", "value": "BB-2210"}',
        '{"action": "TYPE", "text": "Order number", "selector": "//form/input[1]"}',
    ],
    'markdown': [
        '[THOUGHT] The refund policy is under returns.\n[ACTION] [CLICK] "Returns and refunds"\n selector: //nav/a[3]',
        '[THOUGHT] I should search for the order.\n[ACTION] [CLICK] "Find"\n selector: //header/button[1]',
        '[THOUGHT] Enter the order number.\n[ACTION] [TYPE] "Order number"\n selector: //form/input[1]\n value: BB-2210',
        '[THOUGHT] Open returns.\n[ACTION] CLICK Returns and refunds',
    ],
}


def build():
    gate = {fmt: [actions.check(r, fmt) for r in replies] for fmt, replies in REPLIES.items()}
    return {'offered_json': actions.render(actions.OFFERED, 'json'), 'offered_markdown': actions.render(actions.OFFERED, 'markdown'),
            'gate': gate, 'report': actions.report(actions.synthetic_cases())}


if __name__ == '__main__':
    out = build()
    for fmt, results in out['gate'].items():
        for r in results:
            print(f"{fmt:9} {'ACCEPT ' + str(r['action']) if r['ok'] else 'REJECT ' + r['reason']}")
    print(json.dumps(out['report'], indent=1))
    with open('expected.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1)
        f.write('\n')
