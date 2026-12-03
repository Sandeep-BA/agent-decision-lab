"""Tests for hedge.py. Author: Sandeep Belgavi."""
import asyncio, json, unittest
from pathlib import Path
import hedge

HERE = Path(__file__).resolve().parent


class Simulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(r['scenario'], r['slow_share']): r for r in hedge.table(0.04) + hedge.table(0.0)}

    def test_expected_file_is_current(self):
        exp = json.loads((HERE / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, json.loads(json.dumps(hedge.table(0.04) + hedge.table(0.0))))

    def test_first_token_hedge_cuts_p99_when_stalls_exist(self):
        base, h = self.rows[('no hedge', 0.04)], self.rows[('first-token p95 delay', 0.04)]
        self.assertLess(h['p99'], base['p99'] * 0.85)
        self.assertAlmostEqual(h['hedge_rate'], 0.05, delta=0.01)

    def test_total_latency_hedge_does_not_help(self):
        base, h = self.rows[('no hedge', 0.04)], self.rows[('total-latency p95 delay', 0.04)]
        self.assertEqual(h['p99'], base['p99'])
        self.assertGreater(h['tokens_paid_per_call'], base['tokens_paid_per_call'])

    def test_without_stalls_hedging_only_costs(self):
        base, h = self.rows[('no hedge', 0.0)], self.rows[('first-token p90 delay', 0.0)]
        self.assertEqual(h['p99'], base['p99'])
        self.assertGreater(h['extra_input_tokens_pct'], 9)


class AsyncHedge(unittest.TestCase):
    def test_hedge_wins_and_loser_is_cancelled(self):
        cancelled = []

        async def call(delays):
            d = delays.pop(0)
            try:
                await asyncio.sleep(d)
                return d
            except asyncio.CancelledError:
                cancelled.append(d)
                raise

        result, who = asyncio.run(hedge.hedged(call, 0.05, [1.0, 0.01]))
        self.assertEqual((result, who), (0.01, 'hedge'))
        self.assertEqual(cancelled, [1.0])

    def test_fast_primary_sends_no_hedge(self):
        calls = []

        async def call():
            calls.append(1)
            return 'ok'

        self.assertEqual(asyncio.run(hedge.hedged(call, 0.05)), ('ok', 'primary'))
        self.assertEqual(len(calls), 1)


class StreamHedge(unittest.TestCase):
    def test_stream_that_starts_first_wins_and_other_is_closed(self):
        closed, waits = [], [0.5, 0.01]

        async def stream():
            wait = waits.pop(0)
            try:
                await asyncio.sleep(wait)
                for i in range(3):
                    yield f'{wait}:{i}'
            finally:
                closed.append(wait)

        async def go():
            first, it, who = await hedge.hedged_stream(stream, 0.05)
            rest = [c async for c in it]
            return first, rest, who

        first, rest, who = asyncio.run(go())
        self.assertEqual((first, who), ('0.01:0', 'hedge'))
        self.assertEqual(rest, ['0.01:1', '0.01:2'])
        self.assertIn(0.5, closed)


if __name__ == '__main__':
    unittest.main()
