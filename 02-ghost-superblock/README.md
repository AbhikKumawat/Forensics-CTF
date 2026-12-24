# 02 — Ghost Superblock

- **Difficulty:** Hard
- **Category:** Digital Forensics (Filesystem / Firmware Reconstruction)
- **Folder:** `02-ghost-superblock`

## Scenario

A 16 MiB archived firmware volume (`damaged_volume.img`) fails standard inspection because its primary superblock signature was altered while fragmented inode entries point to non-contiguous, CRC-checked records spread among hundreds of decoy files and pseudo-random unallocated noise. Reconstruct layout metadata manually using redundant headers.

## Prerequisites

- Python 3.10+ (standard library only; no root privileges or loop mounts required)
- Optional inspection tools: `xxd`/`hexdump`, `bash` (for `build_image.sh`)

## Build Steps

Using Python directly (cross-platform):

```bash
cd 02-ghost-superblock
export CTF_FLAG="LNMHacks{<conceptual_placeholder>}"
python generate.py --out-dir dist --size-mb 16 --seed 7019
```

Using the Bash wrapper (Linux/macOS/WSL):

```bash
cd 02-ghost-superblock
chmod +x build_image.sh
CTF_FLAG="LNMHacks{<conceptual_placeholder>}" ./build_image.sh dist
```

## Volume Layout Overview

- `512`-byte blocks, default `16 MiB` (`32,768` blocks; configurable via `--size-mb`).
- Block `0`: primary superblock (altered magic `SYNXX200`; `--no-corrupt` retains `SYNFS200` for QA).
- Block `2`: directory table (`etc`, `var/log`, `srv/firmware`, `home/archivist`, `lost+found`).
- Blocks `4..19`: inode table (`240` benign decoy entries + `1` fragmented recovery entry).
- Last block: intact CRC32-verified backup superblock (`SYNFS200`).
- Scattered blocks: `4` non-contiguous `FRG2` framed slices with per-fragment CRC32 checks.

## Verification & Deployment

- Run `python generate.py --out-dir dist --no-corrupt` during QA to validate baseline header alignment before rebuilding with corruption enabled.
- Distribute only `dist/damaged_volume.img` and `dist/SHA256SUMS.txt` (or serve via root [docker-compose.yml](../docker-compose.yml) at `http://<host>:8080/02-ghost-superblock/damaged_volume.img`).
