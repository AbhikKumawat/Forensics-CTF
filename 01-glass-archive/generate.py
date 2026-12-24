"""Generate a competition-ready layered PNG + ZIP forensics artifact (stdlib only).

Embeds deterministic image noise, varied PNG metadata chunks, decoy assets, and
structured archive slack space around a blue-channel LSB layer.
"""

import argparse
import hashlib
import io
import os
import random
import struct
import zipfile
import zlib
from pathlib import Path


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _write_sha256(out_dir: Path, files: list[Path]) -> None:
    lines = []
    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_decoy_png(width: int = 384, height: int = 256, seed: int = 2026) -> bytes:
    """Create a benign preview PNG with synthetic gradient and noise."""
    rng = random.Random(seed)
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            n = rng.randint(-12, 12)
            r = max(0, min(255, (x * 180) // width + 30 + n))
            g = max(0, min(255, (y * 160) // height + 40 + n))
            b = max(0, min(255, 110 + ((x ^ y) & 31) + n))
            raw.extend((r, g, b))
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(_png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)))
    png.extend(_png_chunk(b"tEXt", b"Software\x00MuseumImagingPipeline v2.4"))
    png.extend(_png_chunk(b"tEXt", b"Description\x00Thumbnail preview for catalog index"))
    png.extend(_png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6)))
    png.extend(_png_chunk(b"IEND", b""))
    return bytes(png)


def build_layered_png(payload: bytes, width: int = 512, height: int = 512, seed: int = 4801) -> bytes:
    """Create a noisy 512x512 RGB PNG with metadata chunks and blue-channel LSB data."""
    rng = random.Random(seed)
    # Lightweight XOR mask stored as neutral hex tag in zTXt metadata for fair medium-tier analysis.
    mask = 0x5A
    masked_payload = bytes(b ^ mask for b in payload)
    header = struct.pack(">4sI", b"LMH1", len(masked_payload))
    stream = header + masked_payload
    bits = [(byte >> shift) & 1 for byte in stream for shift in range(7, -1, -1)]
    if len(bits) > width * height:
        raise ValueError("Payload exceeds PNG blue-channel LSB capacity.")

    raw = bytearray()
    bit_idx = 0
    for y in range(height):
        raw.append(0)
        base_g = (y * 190) // height + 24
        for x in range(width):
            noise_r = rng.randint(-18, 18)
            noise_g = rng.randint(-18, 18)
            noise_b = rng.randint(-18, 18)
            r = max(0, min(255, (x * 190) // width + 24 + noise_r))
            g = max(0, min(255, base_g + noise_g))
            b = max(0, min(255, 96 + ((x * 3 + y * 5) & 63) + noise_b))
            if bit_idx < len(bits):
                b = (b & 0xFE) | bits[bit_idx]
                bit_idx += 1
            raw.extend((r, g, b))

    ztxt_note = b"ArchiveNote\x00\x00" + zlib.compress(b"lsb_plane=blue header=LMH1 mask=0x5a\n")

    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(_png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)))
    png.extend(_png_chunk(b"tEXt", b"Software\x00ArchivalScanner 4.1.2"))
    png.extend(_png_chunk(b"tEXt", b"Author\x00Night Shift Imaging Team"))
    png.extend(_png_chunk(b"tEXt", b"Creation Time\x002026-12-24T00:14:22Z"))
    png.extend(_png_chunk(b"tEXt", b"Source\x00Gallery-B Flatbed Unit 03"))
    png.extend(_png_chunk(b"tEXt", b"Comment\x00Decoy check: verify archive slack vs compressed chunks"))
    png.extend(_png_chunk(b"zTXt", ztxt_note))
    png.extend(_png_chunk(b"IDAT", zlib.compress(bytes(raw), level=6)))
    png.extend(_png_chunk(b"IEND", b""))
    return bytes(png)


def build_layered_archive(exhibit_png: bytes, decoy_png: bytes, output_path: Path) -> None:
    """Create a realistic transfer ZIP with decoy entries and trailing slack metadata."""
    rng = random.Random(1337)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "case_memo.txt",
            (
                "EXHIBIT TRANSFER MANIFEST\n"
                "Batch: MM-2026-1224\n"
                "Contents: catalog notes, preview thumbnail, primary scan.\n"
                "Audit Note: automated carving produced false positives on decoy chunks.\n"
            ),
        )
        zf.writestr(
            "docs/intake_log.csv",
            "id,item,status,reviewer\n"
            "001,banner_preview.png,verified,ops\n"
            "002,exhibit_04.png,review-metadata,archivist\n"
            "003,slack_sample.bin,decoy,ops\n",
        )
        zf.writestr("preview/banner_preview.png", decoy_png)
        zf.writestr("media/exhibit_04.png", exhibit_png)
        zf.writestr("cache/slack_sample.bin", rng.randbytes(4096))

    decoy_slack = (
        b"\n---ARCHIVE-SLACK-START---\n"
        b"build_tag=layered_v2\n"
        b"decoy_token=NOT_A_FLAG_IGNORE_PREVIEW\n"
        b"hint=inspect_media_exhibit_04_ztxt_and_blue_lsb\n"
        b"padding=" + rng.randbytes(512).hex().encode("ascii") + b"\n"
        b"---ARCHIVE-SLACK-END---\n"
    )
    output_path.write_bytes(buf.getvalue() + decoy_slack)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate competition-ready layered image/archive artifact.")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory")
    parser.add_argument("--size", type=int, default=512, help="Square dimensions for exhibit PNG (default: 512)")
    parser.add_argument("--seed", type=int, default=4801, help="Deterministic RNG seed")
    parser.add_argument(
        "--flag",
        default=os.environ.get("CTF_FLAG", "LNMHacks{<conceptual_placeholder>}"),
        help="Flag value (CTF_FLAG env var or --flag)",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    decoy_png = build_decoy_png(seed=args.seed + 1)
    exhibit_png = build_layered_png(args.flag.encode("utf-8"), width=args.size, height=args.size, seed=args.seed)

    exhibit_path = args.out_dir / "exhibit_04.png"
    bundle_path = args.out_dir / "layered_bundle.zip"
    exhibit_path.write_bytes(exhibit_png)
    build_layered_archive(exhibit_png, decoy_png, bundle_path)
    _write_sha256(args.out_dir, [exhibit_path, bundle_path])

    print(
        f"01-glass-archive: exhibit_04.png={exhibit_path.stat().st_size} bytes, "
        f"layered_bundle.zip={bundle_path.stat().st_size} bytes ({args.size}x{args.size} RGB)"
    )


if __name__ == "__main__":
    main()
