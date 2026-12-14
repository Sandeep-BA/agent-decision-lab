"""Pre-upgrade checks for OpenTelemetry Collector 0.167.0.

Author: Sandeep Belgavi. Companion to "OpenTelemetry Collector 0.167.0: The Batch
Processor Is Deprecated, and Three Changes to Check Before You Upgrade" on
aicassindra.com.

Reads a collector configuration (JSON, which YAML parsers also accept) and the version
you upgrade from, and reports:

1. pipelines that still use the deprecated batch processor, with the exporter-level
   batching block to add;
2. pipelines that batch twice (batch processor and sending_queue.batch enabled);
3. what the same request-sized queue_size holds after batching moves behind the queue;
4. server TLS blocks with ca_file/ca_pem but no client_ca_file, which 0.167.0 rejects
   while the pkg.configtls.ValidateServerCAFile gate is on;
5. persistent queues (sending_queue.storage) upgraded from before 0.130.0, whose legacy
   metadata 0.167.0 no longer migrates: such a queue starts empty.

Standard library only. The checks encode the 0.167.0 changelog and the batching
migration post; they are not the collector's own validation.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass

BATCH_DEFAULT_MIN_ITEMS = 8192  # batch processor send_batch_size default and sending_queue.batch min_size default


def parse_version(v: str) -> tuple[int, int, int]:
    parts = v.lstrip("v").split(".")
    return int(parts[0]), int(parts[1]), int(parts[2]) if len(parts) > 2 else 0


@dataclass
class Finding:
    code: str
    where: str
    message: str


def _kind(component_id: str) -> str:
    return component_id.split("/", 1)[0]


def check(config: dict, upgrade_from: str, avg_items_per_request: int = 100) -> list[Finding]:
    out: list[Finding] = []
    exporters = config.get("exporters", {}) or {}
    receivers = config.get("receivers", {}) or {}
    processors = config.get("processors", {}) or {}
    pipelines = (config.get("service", {}) or {}).get("pipelines", {}) or {}

    for name, p in pipelines.items():
        batch_procs = [x for x in p.get("processors", []) if _kind(x) == "batch"]
        if not batch_procs:
            continue
        out.append(Finding("BATCH_PROCESSOR_DEPRECATED", f"service.pipelines.{name}",
                           f"uses {', '.join(batch_procs)}; remove it and set sending_queue.batch.enabled: true on "
                           f"{', '.join(p.get('exporters', []))} (or use queue_batch)"))
        for exp in p.get("exporters", []):
            q = (exporters.get(exp) or {}).get("sending_queue") or {}
            if (q.get("batch") or {}).get("enabled"):
                out.append(Finding("DOUBLE_BATCHING", f"service.pipelines.{name}",
                                   f"{exp} already batches in sending_queue; the batch processor batches again"))
            sizer = q.get("sizer", "requests")
            size = q.get("queue_size", 1000)
            if sizer == "requests":
                per_batch = (processors.get(batch_procs[0]) or {}).get("send_batch_size", BATCH_DEFAULT_MIN_ITEMS)
                before, after = size * per_batch, size * avg_items_per_request
                out.append(Finding("QUEUE_HOLDS_LESS_AFTER_MIGRATION", f"exporters.{exp}.sending_queue",
                                   f"queue_size {size} requests holds up to about {before:,} items behind the batch processor "
                                   f"(if batches reach send_batch_size) but about {after:,} items once batching moves behind the queue "
                                   f"({avg_items_per_request} items per incoming request); size it in items or bytes"))

    for rid, r in receivers.items():
        for proto, cfg in ((r or {}).get("protocols") or {"": r}).items():
            tls = (cfg or {}).get("tls") or {}
            if (tls.get("ca_file") or tls.get("ca_pem")) and not tls.get("client_ca_file"):
                where = f"receivers.{rid}" + (f".protocols.{proto}" if proto else "") + ".tls"
                out.append(Finding("SERVER_CA_FILE_WITHOUT_CLIENT_CA", where,
                                   "ca_file never verified clients on a server; 0.167.0 rejects this block. "
                                   "Use client_ca_file to require client certificates, or drop ca_file"))

    if parse_version(upgrade_from) < (0, 130, 0):
        for eid, e in exporters.items():
            q = (e or {}).get("sending_queue") or {}
            if q.get("storage"):
                out.append(Finding("PERSISTENT_QUEUE_STARTS_EMPTY", f"exporters.{eid}.sending_queue.storage",
                                   f"upgrading from {upgrade_from}: 0.167.0 no longer reads the legacy ri/wi/di metadata, "
                                   "so queued data is not migrated. Drain the queue first, or run a 0.130.0-0.166.x "
                                   "release once so it rewrites the metadata"))
    return out


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: python collector_check.py <config.json> <upgrade-from-version> [avg-items-per-request]")
        return 2
    with open(sys.argv[1], encoding="utf-8") as fh:
        config = json.load(fh)
    avg = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    findings = check(config, sys.argv[2], avg)
    for f in findings:
        print(f"{f.code:<34} {f.where}\n    {f.message}")
    print(f"{len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
