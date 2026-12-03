"""Hedged model calls: tail latency gained against tokens paid. Author: Sandeep Belgavi.

Original teaching example, standard library only. A model call's latency is split into two parts:
  wait  - queueing and time to first token, drawn independently for every attempt (a hedge can help);
  gen   - output_tokens / tokens_per_second, identical for both attempts (a hedge cannot help).
A hedge is sent only if the first attempt has not finished after `delay` seconds; the first attempt to
finish wins and the other is cancelled at that moment. Input tokens of every sent attempt are counted as
paid; output tokens of the loser are counted up to cancellation. Check your provider's billing rules.
All numbers are synthetic; nothing calls a model.
"""
import argparse, asyncio, json, math, random, sys


def draw_wait(rng, slow_share, base_median=0.6, slow_extra=6.0):
    w = base_median * math.exp(rng.gauss(0, 0.35))
    if rng.random() < slow_share:
        w += slow_extra * rng.random() + 2.0               # a stalled replica or a long queue
    return w


def simulate(n=20000, delay=None, mode='ttft', slow_share=0.04, out_tokens=(150, 600), tps=60.0, in_tokens=3000, seed=28):
    """mode 'total': hedge when the whole answer has not arrived after `delay`; keep both until one finishes.
    mode 'ttft' : hedge when no first token has arrived after `delay`; commit to whichever stream starts first
                  and cancel the other before it generates anything."""
    rng = random.Random(seed)
    lat, ttfts, hedges, paid_in, paid_out = [], [], 0, 0, 0
    for _ in range(n):
        out = rng.randint(*out_tokens)
        gen = out / tps
        w1 = draw_wait(rng, slow_share)
        w2 = draw_wait(rng, slow_share)                     # drawn always, so every mode sees the same calls
        paid_in += in_tokens
        trigger = w1 if mode == 'ttft' else w1 + gen
        if delay is None or trigger <= delay:
            lat.append(w1 + gen); ttfts.append(w1); paid_out += out
            continue
        hedges += 1
        paid_in += in_tokens
        if mode == 'ttft':
            first = min(w1, delay + w2)                     # commit to the first stream that starts
            lat.append(first + gen); ttfts.append(first); paid_out += out
            continue
        t1, t2 = w1 + gen, delay + w2 + gen
        win = min(t1, t2)
        lose_wait = delay + w2 if t1 <= t2 else w1          # when the loser's first token arrived
        produced = max(0.0, min(out, (win - lose_wait) * tps))
        lat.append(win); ttfts.append(min(w1, delay + w2)); paid_out += out + int(produced)
    lat.sort(); ttfts.sort()
    q = lambda xs, p: round(xs[min(len(xs) - 1, int(p * len(xs)))], 2)
    return {'mode': mode, 'delay': delay, 'p50': q(lat, 0.50), 'p95': q(lat, 0.95), 'p99': q(lat, 0.99),
            'ttft_p99': q(ttfts, 0.99), 'hedge_rate': round(hedges / n, 4),
            'extra_input_tokens_pct': round(100 * (paid_in - n * in_tokens) / (n * in_tokens), 2),
            'tokens_paid_per_call': round((paid_in + paid_out) / n, 1)}


def quantile_delay(q, kind='ttft', **kw):
    """Pick the hedge delay from the no-hedge distribution: of time to first token (kind 'ttft') or of total latency."""
    rng = random.Random(kw.get('seed', 28))
    n = 20000
    xs = []
    for _ in range(n):
        out = rng.randint(*kw.get('out_tokens', (150, 600)))
        w1 = draw_wait(rng, kw.get('slow_share', 0.04)); draw_wait(rng, kw.get('slow_share', 0.04))
        xs.append(w1 if kind == 'ttft' else w1 + out / kw.get('tps', 60.0))
    xs.sort()
    return round(xs[int(q * n)], 2)


async def hedged(call, delay, *args):
    """Run call(*args); if it has not finished after `delay` seconds start a second copy; return the first result
    and cancel the other. Only for side-effect-free calls."""
    first = asyncio.create_task(call(*args))
    done, _ = await asyncio.wait({first}, timeout=delay)
    if done:
        return first.result(), 'primary'
    second = asyncio.create_task(call(*args))
    done, pending = await asyncio.wait({first, second}, return_when=asyncio.FIRST_COMPLETED)
    for t in pending:
        t.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    winner = done.pop()
    return winner.result(), 'primary' if winner is first else 'hedge'


async def hedged_stream(open_stream, delay):
    """open_stream() returns an async iterator of chunks. If no chunk arrives within `delay` seconds, open a second
    stream; commit to whichever yields its first chunk first, close the other, and return (first_chunk, iterator, who)."""
    async def first_chunk(it):
        return await it.__anext__()

    a = open_stream()
    ta = asyncio.create_task(first_chunk(a))
    done, _ = await asyncio.wait({ta}, timeout=delay)
    if done:
        return ta.result(), a, 'primary'
    b = open_stream()
    tb = asyncio.create_task(first_chunk(b))
    done, pending = await asyncio.wait({ta, tb}, return_when=asyncio.FIRST_COMPLETED)
    for t in pending:
        t.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    winner = done.pop()
    loser_it = b if winner is ta else a
    if hasattr(loser_it, 'aclose'):
        await loser_it.aclose()                  # releases the connection; whether generation and billing stop is provider-specific
    return winner.result(), (a if winner is ta else b), ('primary' if winner is ta else 'hedge')


SCENARIOS = [
    ('no hedge', None, 'ttft'),
    ('total-latency p95 delay', 'total95', 'total'),
    ('first-token p95 delay', 'ttft95', 'ttft'),
    ('first-token p90 delay', 'ttft90', 'ttft'),
]


def table(slow_share=0.04):
    delays = {'total95': quantile_delay(0.95, 'total', slow_share=slow_share), 'ttft95': quantile_delay(0.95, 'ttft', slow_share=slow_share),
              'ttft90': quantile_delay(0.90, 'ttft', slow_share=slow_share)}
    rows = []
    for name, d, mode in SCENARIOS:
        r = simulate(delay=delays.get(d), mode=mode, slow_share=slow_share)
        r['scenario'] = name; r['slow_share'] = slow_share; rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    rows = table(0.04) + table(0.0)
    text = json.dumps(rows, indent=2)
    if a.write:
        from pathlib import Path
        (Path(__file__).resolve().parent / 'expected.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    sys.exit(main())
