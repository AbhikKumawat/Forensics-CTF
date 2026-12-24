# LNMHacks — Digital Forensics CTF

A self-contained, sandboxed 48-hour college CTF suite focused on analytical and defensive digital forensics.

## Challenges

| # | Challenge | Difficulty | Focus | Docs |
| --- | --- | --- | --- | --- |
| 01 | **The Glass Archive** (`01-glass-archive`) | Medium | Layered Image & Archive Forensics | [README](01-glass-archive/README.md) |
| 02 | **Ghost Superblock** (`02-ghost-superblock`) | Hard | Corrupted Filesystem & Firmware Carve | [README](02-ghost-superblock/README.md) |
| 03 | **Drift Signal** (`03-drift-signal`) | Hard | Memory Dump & Network Timeline Correlation | [README](03-drift-signal/README.md) |

High-level organizer notes and QA checks live in [solutions/README.md](solutions/README.md).

## Flag Configuration

All generators read `CTF_FLAG` (or `--flag`) at build time and default to `LNMHacks{<conceptual_placeholder>}` so real event flags are never committed to Git.

## Quick Start

1. Generate release artifacts into `./artifacts/` (gitignored):
   ```bash
   export CTF_FLAG="LNMHacks{<conceptual_placeholder>}"
   python 01-glass-archive/generate.py --out-dir artifacts/01-glass-archive
   python 02-ghost-superblock/generate.py --out-dir artifacts/02-ghost-superblock
   python 03-drift-signal/generate_memory.py --out-dir artifacts/03-drift-signal
   python 03-drift-signal/generate_pcap.py --out-dir artifacts/03-drift-signal
   ```
   (Use a unique `CTF_FLAG` per challenge in production; pass the same value to both scripts in `03-drift-signal`.)

2. Optionally serve `./artifacts/` read-only over HTTP (`http://localhost:8080`):
   ```bash
   docker compose up -d
   ```

3. Upload only the generated challenge files and `SHA256SUMS.txt` from `./artifacts/` to your CTF platform.
