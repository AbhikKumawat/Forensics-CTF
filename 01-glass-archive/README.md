# 01 — The Glass Archive

- **Difficulty:** Medium
- **Category:** Digital Forensics (Image / Archive Analysis)
- **Folder:** `01-glass-archive`

## Scenario

An exhibit transfer bundle (`layered_bundle.zip`) contains intake logs, a catalog preview thumbnail, a binary cache blob, and the primary gallery scan (`media/exhibit_04.png`). Inspect the archive structure, trailing slack metadata, PNG chunks, and image bit planes methodically rather than relying on one-click scanners.

## Prerequisites

- Python 3.10+ (standard library only; no external dependencies required)

## Build Steps

```bash
cd 01-glass-archive
export CTF_FLAG="LNMHacks{<conceptual_placeholder>}"
python generate.py --out-dir dist --size 512 --seed 4801
```

On Windows PowerShell:

```powershell
cd 01-glass-archive
$env:CTF_FLAG = "LNMHacks{<conceptual_placeholder>}"
python generate.py --out-dir dist --size 512 --seed 4801
```

## Generated Artifacts

- `dist/exhibit_04.png` — noisy 512×512 RGB PNG containing `tEXt` metadata tags, a compressed `zTXt` archive note, and a framed blue-channel LSB layer.
- `dist/layered_bundle.zip` — multi-entry ZIP bundle with `case_memo.txt`, `docs/intake_log.csv`, decoy `preview/banner_preview.png`, `cache/slack_sample.bin`, `media/exhibit_04.png`, and trailing slack metadata.
- `dist/SHA256SUMS.txt` — SHA-256 digests for release verification.

## Deployment & Distribution

- Offline file-based challenge (or serve via root [docker-compose.yml](../docker-compose.yml) at `http://<host>:8080/01-glass-archive/layered_bundle.zip`).
- Distribute only `dist/layered_bundle.zip` and `dist/SHA256SUMS.txt`; keep `generate.py` organizer-only.
