# 03 — Drift Signal

- **Difficulty:** Hard
- **Category:** Digital Forensics (Memory & Network Timeline Correlation)
- **Folder:** `03-drift-signal`

## Scenario

An incident capture pairs a synthetic volatile-memory telemetry log (`memory_timeline.jsonl`, default `2,000` records) with a packet capture (`capture.pcap`, default `3,200` packets). Interleaved process/network noise (DNS, HTTP, TCP control traffic, and decoy UDP frames), clock skew between the two sources, and a lightweight framed UDP header require cross-source timeline correlation.

## Prerequisites & Resource Requirements

- Python 3.10+ (standard library only; no external packages required)
- Minimal runtime resources (< 2 MB output by default)
- Optional analyst inspection tools: Wireshark / `tshark`, `jq`

## Build & Packaging Steps

```bash
cd 03-drift-signal
export CTF_FLAG="LNMHacks{<conceptual_placeholder>}"
python generate_memory.py --out-dir dist --records 2000 --skew-seconds 37 --seed 8842
python generate_pcap.py --out-dir dist --packets 3200 --seed 9917
```

On Windows PowerShell:

```powershell
cd 03-drift-signal
$env:CTF_FLAG = "LNMHacks{<conceptual_placeholder>}"
python generate_memory.py --out-dir dist --records 2000 --skew-seconds 37 --seed 8842
python generate_pcap.py --out-dir dist --packets 3200 --seed 9917
```

## Artifact Summary

- `dist/memory_timeline.jsonl` — `2,000` newline-delimited JSON process records across `systemd`, `journald`, `sshd`, `nginx`, `postgres`, `cron`, `auditd`, `archiver`, and `sync_daemon`, shifted by `--skew-seconds`.
- `dist/capture.pcap` — classic libpcap Ethernet/IPv4/UDP/TCP capture interleaving synthetic DNS/HTTP/TCP chatter, decoy UDP frames, and sequenced `0xA5`-framed records.
- `dist/SHA256SUMS.txt` — SHA-256 digests covering both artifacts.

## Organizer Validation Notes

- Ensure both scripts receive the **same** `CTF_FLAG` value at build time inside an isolated staging directory.
- Distribute only `dist/memory_timeline.jsonl`, `dist/capture.pcap`, and `dist/SHA256SUMS.txt` (or serve via root [docker-compose.yml](../docker-compose.yml)). Keep generator scripts private.
