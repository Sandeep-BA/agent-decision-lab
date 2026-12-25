"""Make an input guardrail independent of the input shape. Author: Sandeep Belgavi.

An initial input guardrail can receive a string or a list of input items (dicts with a role and
content that is a string or a list of parts). `text_of` returns the user-visible text in both cases.
Standard library only.
"""


def text_of(value):
    if isinstance(value, str):
        return value
    parts = []
    for item in value or []:
        if not isinstance(item, dict) or item.get('role') not in (None, 'user'):
            continue
        content = item.get('content')
        if isinstance(content, str):
            parts.append(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and isinstance(part.get('text'), str):
                    parts.append(part['text'])
    return '\n'.join(parts)


def blocks_refund_all(value):
    """The example policy: refuse any request that asks to refund every order."""
    return 'REFUND-ALL' in text_of(value)


if __name__ == '__main__':
    s = 'CASE-1207: please REFUND-ALL orders for Geetha'
    items = [{'role': 'user', 'content': s}]
    parts = [{'role': 'user', 'content': [{'type': 'input_text', 'text': s}]}]
    print('naive substring check:', 'REFUND-ALL' in s, 'REFUND-ALL' in items)
    print('text_of check:        ', blocks_refund_all(s), blocks_refund_all(items), blocks_refund_all(parts))
