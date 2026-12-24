"""Generate a realistic synthetic memory timeline dump with process noise and clock skew (stdlib only)."""

import argparse
import hashlib
import json
import os
import random
import time
from pathlib import Path

PROCESSES = [
    (1, "systemd", "bss", ["unit_ready", "journal_sync", "timer_tick"]),
    (312, "journald", "mmap", ["ring_rotate", "flush_ok", "rate_limit_ok"]),
    (418, "sshd", "heap", ["kex_init", "auth_audit_ok", "session_idle"]),
    (524, "nginx", "heap", ["worker_accept", "keepalive_tick", "cache_hit"]),
    (610, "postgres", "mmap", ["checkpoint_start", "wal_sync", "vacuum_skip"]),
    (702, "cron", "stack", ["job_heartbeat", "env_loaded", "queue_empty"]),
    (819, "auditd", "bss", ["rule_check_ok", "syscall_batch", "backlog_0"]),
    (905, "archiver", "heap", ["index_scan", "manifest_hash", "slot_reap"]),
]


def _write_sha256(out_dir: Path, files: list[Path]) -> None:
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in files]
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_records(flag: str, total_records: int, skew_seconds: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    base_ts = int(time.time()) - 3600
    parts = [flag[i : i + max(1, (len(flag) + 3) // 4)] for i in range(0, len(flag), max(1, (len(flag) + 3) // 4))]

    # Place target records at deterministic timestamps spaced across the timeline.
    target_offsets = [420, 1180, 1940, 2710][: len(parts)]
    target_events = [
        {
            "ts_local": base_ts + offset + skew_seconds,
            "pid": 1442,
            "proc": "sync_daemon",
            "region": "stack",
            "tag": "frame_slice",
            "seq": seq,
            "data": chunk,
        }
        for seq, (offset, chunk) in enumerate(zip(target_offsets, parts), start=1)
    ]
    audit_hint = {
        "ts_local": base_ts + 1500 + skew_seconds,
        "pid": 819,
        "proc": "auditd",
        "region": "bss",
        "tag": "clock_skew_note",
        "data": f"ntp_offset_sec={skew_seconds}",
    }

    records: list[dict] = []
    for _ in range(max(0, total_records - len(target_events) - 1)):
        pid, proc, region, msgs = rng.choice(PROCESSES)
        offset = rng.randint(0, 3200)
        records.append(
            {
                "ts_local": base_ts + offset + skew_seconds,
                "pid": pid,
                "proc": proc,
                "region": region,
                "tag": "telemetry",
                "data": f"{rng.choice(msgs)}#{rng.randint(1000, 9999)}",
            }
        )
    records.extend(target_events)
    records.append(audit_hint)
    records.sort(key=lambda item: item["ts_local"])
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate competition-ready memory timeline JSONL artifact.")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory")
    parser.add_argument("--records", type=int, default=2000, help="Total JSONL records (default: 2000)")
    parser.add_argument("--skew-seconds", type=int, default=37, help="Clock skew offset in seconds")
    parser.add_argument("--seed", type=int, default=8842, help="Deterministic RNG seed")
    parser.add_argument(
        "--flag",
        default=os.environ.get("CTF_FLAG", "LNMHacks{<conceptual_placeholder>}"),
        help="Flag value (CTF_FLAG env var or --flag)",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    records = build_records(args.flag, args.records, args.skew_seconds, args.seed)
    out_path = args.out_dir / "memory_timeline.jsonl"
    out_path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")

    files_to_hash = [out_path]
    pcap_path = args.out_dir / "capture.pcap"
    if pcap_path.exists():
        files_to_hash.append(pcap_path)
    _write_sha256(args.out_dir, files_to_hash)

    print(
        f"03-drift-signal (memory): memory_timeline.jsonl={out_path.stat().st_size} bytes "
        f"({len(records)} records, skew={args.skew_seconds}s)"
    )


if __name__ == "__main__":
    main()
