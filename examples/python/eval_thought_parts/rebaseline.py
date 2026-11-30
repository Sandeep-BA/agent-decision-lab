"""Re-baseline stored eval responses after judges stop reading thought parts. Author: Sandeep Belgavi.

Before the ADK fix (google/adk-python commit dd7161f, 7 November 2026) several eval metrics built the response
text by joining every text part, including parts marked thought=True. This file works on plain dictionaries in
the shape of google.genai Content ({'role', 'parts': [{'text', 'thought'}]}) so it runs without ADK installed.
`visible_text` mirrors the fixed behaviour; `all_text` mirrors the old one. The scorer is a deliberately simple
rubric check (required phrases present, forbidden phrases absent) standing in for a judge; no model is called.
"""


def all_text(content):
    """Old behaviour: every text part, thoughts included, joined by newlines."""
    return '\n'.join(p['text'] for p in content.get('parts', []) if p.get('text'))


def visible_text(content):
    """Fixed behaviour: thought parts skipped. A thought-only response becomes an empty answer."""
    return '\n'.join(p['text'] for p in content.get('parts', []) if p.get('text') and not p.get('thought'))


def rubric_score(text, must, must_not):
    t = text.lower()
    hits = sum(1 for m in must if m.lower() in t)
    bad = any(m.lower() in t for m in must_not)
    return 0.0 if bad or not must else round(hits / len(must), 3)


def rebaseline(cases):
    """Score each stored response both ways and report the rows whose score moves."""
    rows = []
    for c in cases:
        old = rubric_score(all_text(c['response']), c['must'], c.get('must_not', []))
        new = rubric_score(visible_text(c['response']), c['must'], c.get('must_not', []))
        thoughts = sum(1 for p in c['response'].get('parts', []) if p.get('thought'))
        rows.append({'case': c['id'], 'thought_parts': thoughts, 'old': old, 'new': new, 'moved': old != new})
    moved = [r for r in rows if r['moved']]
    mean = lambda k: round(sum(r[k] for r in rows) / len(rows), 3)
    return {'cases': len(rows), 'with_thoughts': sum(1 for r in rows if r['thought_parts']), 'moved': len(moved),
            'mean_old': mean('old'), 'mean_new': mean('new'), 'rows': rows}
