# Organizer Verification & Conceptual Notes

High-level summaries and QA checks for the **LNMHacks Digital Forensics CTF** suite. No final flags, answer keys, or scoring rubrics are stored here.

## Conceptual Summaries

- **`01-glass-archive` (The Glass Archive):** Pairs noisy image bit-plane embedding with structured archive slack and multi-chunk PNG metadata so analysts must inspect format layers methodically rather than relying on plain string carving. Defensively, ingestion pipelines should validate canonical container structure, strip non-essential metadata, and re-encode untrusted media.
- **`02-ghost-superblock` (Ghost Superblock):** Scales a damaged disk layout to multi-megabyte size with corrupted primary metadata, a CRC-checked backup superblock, decoy files, and fragmented data blocks hidden in pseudo-random noise. Defensively, resilient storage systems depend on redundant checksummed metadata, backup headers, and integrity auditing of unallocated space.
- **`03-drift-signal` (Drift Signal):** Correlates thousands of interleaved network packets (DNS/HTTP/TCP/decoy UDP) with time-skewed process telemetry logs to illustrate multi-source incident reconstruction. Defensively, reliable investigations require synchronized clocks (NTP), authenticated log shipping, and consistent schema retention across host and network sensors.

## Organizer Verification Checklist

- [ ] Inject event-specific `CTF_FLAG` values via environment variable or `--flag` only at staging build time; confirm source files retain only `LNMHacks{<conceptual_placeholder>}` defaults.
- [ ] Run `python -m py_compile` on all four generator scripts.
- [ ] Confirm generated `SHA256SUMS.txt` files match artifacts published to participants.
- [ ] Verify `02-ghost-superblock/damaged_volume.img` builds cleanly in both default (damaged) and `--no-corrupt` QA modes.
- [ ] Confirm `03-drift-signal` memory and PCAP artifacts are generated from the identical `CTF_FLAG` value.
- [ ] Keep `solutions/` and all generator scripts out of the public participant distribution.

Flags:
Medium: 01-glass-archive — The Glass Archive — LNMHacks{l4y3r5_h1d3_7h3_7ru7h}

Hard 1: 02-ghost-superblock — Ghost Superblock — LNMHacks{c0rrup73d_5up3rbl0ck_r3bu1ld}

Hard 2: 03-drift-signal — Drift Signal — LNMHacks{71m3l1n3_5k3w_d3c0d3d}

