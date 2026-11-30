"""A long agent tool call with and without heartbeats: when is a dead worker noticed, and where does the retry start?
Author: Sandeep Belgavi.

A discrete-time simulation of the timeout rules in the Temporal documentation (Start-To-Close, Heartbeat Timeout,
worker-side heartbeat throttling at the smaller of 0.8 x the heartbeat timeout and 60 s). It does not run Temporal. The tool re-indexes
1,200 synthetic catalogue records in 12 chunks of 100; each chunk takes 30 s; the first worker dies after chunk 7.
"""
from __future__ import annotations

import json

CHUNKS, CHUNK_S, CRASH_AFTER = 12, 30, 7
MAX_THROTTLE_S = 60


def simulate(*, start_to_close_s: int, heartbeat_timeout_s: int | None, record_progress: bool, idempotent_writes: bool):
    """Returns detection time, where attempt 2 starts, total wall time, records written twice."""
    if heartbeat_timeout_s is not None and heartbeat_timeout_s > start_to_close_s:
        heartbeat_timeout_s = start_to_close_s          # documented: capped at Start-To-Close
    # Documented throttle: the smaller of 0.8 x heartbeat timeout and maxHeartbeatThrottleInterval (60 s by default).
    throttle = min(0.8 * heartbeat_timeout_s, MAX_THROTTLE_S) if heartbeat_timeout_s else None
    # Attempt 1: chunk i finishes at (i+1)*CHUNK_S. Worker records a heartbeat after every chunk;
    # the SDK forwards at most one per throttle interval, carrying the latest details.
    sent = []                                           # (server time, chunks done)
    last_sent_t = None
    for i in range(CRASH_AFTER):
        t = (i + 1) * CHUNK_S
        if throttle is not None and (last_sent_t is None or t - last_sent_t >= throttle):
            sent.append((t, i + 1))
            last_sent_t = t
    crash_t = CRASH_AFTER * CHUNK_S
    if heartbeat_timeout_s:
        last_hb = sent[-1][0] if sent else 0
        detect_t = min(last_hb + heartbeat_timeout_s, start_to_close_s)
    else:
        detect_t = start_to_close_s
    resume_from = sent[-1][1] if (record_progress and sent) else 0
    redo = CRASH_AFTER - resume_from                    # chunks attempt 2 repeats
    total = detect_t + (CHUNKS - resume_from) * CHUNK_S
    duplicates = 0 if idempotent_writes else redo * 100
    return {'detected_after_crash_s': detect_t - crash_t, 'attempt2_starts_at_chunk': resume_from + 1, 'chunks_repeated': redo,
            'total_s': total, 'records_written_twice': duplicates, 'heartbeats_received': len(sent)}


def cases():
    return {
        'no_heartbeat_30min': simulate(start_to_close_s=1800, heartbeat_timeout_s=None, record_progress=False, idempotent_writes=True),
        'heartbeat_no_details': simulate(start_to_close_s=1800, heartbeat_timeout_s=90, record_progress=False, idempotent_writes=True),
        'heartbeat_with_details': simulate(start_to_close_s=1800, heartbeat_timeout_s=90, record_progress=True, idempotent_writes=True),
        'heartbeat_timeout_above_limit': simulate(start_to_close_s=600, heartbeat_timeout_s=900, record_progress=True, idempotent_writes=True),
    }


class Sink:
    """Where chunk results land. Upsert by record id makes a repeated chunk harmless; insert does not."""
    def __init__(self, idempotent: bool):
        self.rows, self.idempotent, self.writes = {}, idempotent, 0

    def write_chunk(self, chunk: int):
        for rid in range(chunk * 100, chunk * 100 + 100):
            self.writes += 1
            key = rid if self.idempotent else (rid, self.writes)
            self.rows[key] = {'record': rid, 'index_version': 'v2026-11-06'}


def run_tool(sink: Sink, start_chunk: int, crash_after: int | None, heartbeat):
    """The tool body: resume from heartbeat details, write a chunk, then record progress."""
    for c in range(start_chunk, CHUNKS):
        sink.write_chunk(c)
        heartbeat(c + 1)                               # details = chunks fully written
        if crash_after is not None and c + 1 == crash_after:
            return 'crashed'
    return 'done'


def two_attempts(idempotent: bool, recorded_lag_chunks: int):
    """Attempt 1 dies after chunk 7; the server only kept details from `recorded_lag_chunks` earlier."""
    sink, progress = Sink(idempotent), []
    run_tool(sink, 0, CRASH_AFTER, progress.append)
    resume = progress[-1 - recorded_lag_chunks] if len(progress) > recorded_lag_chunks else 0
    run_tool(sink, resume, None, lambda d: None)
    return {'resume_chunk': resume + 1, 'distinct_records': len({v['record'] for v in sink.rows.values()}), 'rows_stored': len(sink.rows)}


if __name__ == '__main__':
    print(json.dumps({'timing': cases(), 'upsert_with_lag': two_attempts(True, 1), 'insert_with_lag': two_attempts(False, 1)}, indent=2))
