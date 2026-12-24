"""Build a multi-megabyte synthetic disk image with directory trees, decoy data,
fragmented non-contiguous blocks, and corrupted superblock metadata (stdlib only).
"""

import argparse
import hashlib
import os
import random
import struct
import zlib
from pathlib import Path

BLOCK_SIZE = 512
REAL_MAGIC = b"SYNFS200"
DAMAGED_MAGIC = b"SYNXX200"


def write_block(img: bytearray, idx: int, data: bytes) -> None:
    if len(data) > BLOCK_SIZE:
        raise ValueError(f"Block {idx} data ({len(data)}) exceeds {BLOCK_SIZE} bytes.")
    start = idx * BLOCK_SIZE
    img[start : start + BLOCK_SIZE] = data.ljust(BLOCK_SIZE, b"\x00")


def _write_sha256(out_dir: Path, files: list[Path]) -> None:
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in files]
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _split_chunks(data: bytes, parts: int) -> list[bytes]:
    size = max(1, (len(data) + parts - 1) // parts)
    return [data[i : i + size] for i in range(0, len(data), size)]


def build_image(
    flag: bytes,
    output_path: Path,
    size_mb: int = 16,
    corrupt_header: bool = True,
    seed: int = 7019,
) -> dict[str, int]:
    if size_mb < 4:
        raise ValueError("size_mb must be >= 4 for realistic layout.")
    rng = random.Random(seed)
    total_bytes = size_mb * 1024 * 1024
    num_blocks = total_bytes // BLOCK_SIZE

    # Fill baseline image with pseudo-random unallocated noise so raw string scans are noisy.
    img = bytearray(rng.randbytes(total_bytes))

    # Reserve layout blocks.
    superblock_idx = 0
    backup_sb_idx = num_blocks - 1
    dir_table_idx = 2
    inode_table_start = 4
    inode_table_blocks = 16
    used_blocks = {superblock_idx, backup_sb_idx, dir_table_idx}
    used_blocks.update(range(inode_table_start, inode_table_start + inode_table_blocks))

    # Populate realistic directory paths and benign decoy files across the volume.
    directories = [
        "etc",
        "var/log",
        "srv/firmware",
        "home/archivist",
        "lost+found",
    ]
    dir_records = bytearray()
    for dir_id, name in enumerate(directories, start=1):
        dir_records.extend(struct.pack(">H30s", dir_id, name.encode("ascii")))
    write_block(img, dir_table_idx, bytes(dir_records))

    # Target fragmented data blocks scattered across non-contiguous regions.
    xor_key = 0x37
    encoded = bytes(b ^ xor_key for b in flag)
    chunks = _split_chunks(encoded, 4)
    target_blocks: list[int] = []
    for slot in range(len(chunks)):
        lo = (num_blocks // (len(chunks) + 1)) * (slot + 1) - 120
        hi = lo + 240
        blk = rng.randint(max(64, lo), min(num_blocks - 64, hi))
        while blk in used_blocks:
            blk += 1
        used_blocks.add(blk)
        target_blocks.append(blk)

    for seq, (blk, chunk) in enumerate(zip(target_blocks, chunks), start=1):
        crc = zlib.crc32(chunk) & 0xFFFFFFFF
        rec = struct.pack(">4sBBHI", b"FRG2", seq, len(chunks), len(chunk), crc) + chunk
        write_block(img, blk, rec)

    # Create decoy files with plausible names and structured log/config text.
    decoy_templates = [
        ("etc/fstab.bak", b"# synthetic fstab backup\n/dev/loop0 /mnt/archive synfs ro 0 0\n"),
        ("etc/audit.conf", b"mode=paranoid\nchecksum=crc32\nrotation=hourly\n"),
        ("var/log/boot.log", b"[INFO] mounting synthetic volume\n[WARN] primary magic mismatch\n"),
        ("var/log/fsck.log", b"[CHECK] backup superblock located at tail sector\n"),
        ("srv/firmware/manifest.txt", b"fw_ver=2.0.9\nstatus=signed\nnote=fragmented_test_record\n"),
        ("srv/firmware/decoy_blob.bin", b"DECOY_SECTOR: stale image record; ignore during carve.\n"),
        ("home/archivist/notes.txt", b"Cross-check tail superblock and FRG2 extent pointers.\n"),
        ("lost+found/orphan_01.dat", b"ORPHAN: incomplete legacy block from prior snapshot.\n"),
    ]
    inode_entries: list[bytes] = []
    decoy_count = 0

    # Generate 240 decoy entries plus 1 real fragmented entry.
    for i in range(240):
        name_tpl, body = decoy_templates[i % len(decoy_templates)]
        fname = f"{name_tpl}.{i:03d}" if i >= len(decoy_templates) else name_tpl
        blk = rng.randint(32, num_blocks - 32)
        while blk in used_blocks:
            blk = (blk + 1) % (num_blocks - 32)
            if blk < 32:
                blk = 32
        used_blocks.add(blk)
        payload = body + f"entry={i:03d} nonce={rng.randint(100000, 999999)}\n".encode("ascii")
        write_block(img, blk, payload)
        inode_entries.append(
            struct.pack(">32sIIIIII", fname.encode("ascii")[:32], 0, len(payload), blk, 0, 0, 0)
        )
        decoy_count += 1

    # Real inode entry referencing the 4 non-contiguous FRG2 blocks (stored with xor_key hint flag=0x37).
    padded_blocks = target_blocks + [0] * (4 - len(target_blocks))
    inode_entries.append(
        struct.pack(
            ">32sIIIIII",
            b"srv/firmware/recovery.ext",
            xor_key,
            len(encoded),
            padded_blocks[0],
            padded_blocks[1],
            padded_blocks[2],
            padded_blocks[3],
        )
    )
    rng.shuffle(inode_entries)

    # Write inode entries (56 bytes each -> 9 per block).
    per_block = BLOCK_SIZE // 56
    for idx in range(inode_table_blocks):
        slice_entries = inode_entries[idx * per_block : (idx + 1) * per_block]
        write_block(img, inode_table_start + idx, b"".join(slice_entries))

    # Write damaged primary superblock (block 0) and intact CRC32-verified backup superblock (last block).
    sb_body = struct.pack(">IIIIII", BLOCK_SIZE, num_blocks, dir_table_idx, inode_table_start, inode_table_blocks, len(inode_entries))
    sb_crc = zlib.crc32(REAL_MAGIC + sb_body) & 0xFFFFFFFF
    write_block(img, superblock_idx, (DAMAGED_MAGIC if corrupt_header else REAL_MAGIC) + sb_body + struct.pack(">I", sb_crc))
    write_block(img, backup_sb_idx, REAL_MAGIC + sb_body + struct.pack(">I", sb_crc))

    output_path.write_bytes(bytes(img))
    return {
        "bytes": len(img),
        "blocks": num_blocks,
        "decoys": decoy_count,
        "inodes": len(inode_entries),
        "fragments": len(target_blocks),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate competition-ready corrupted filesystem image.")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory")
    parser.add_argument("--size-mb", type=int, default=16, help="Disk image size in MiB (default: 16)")
    parser.add_argument("--seed", type=int, default=7019, help="Deterministic RNG seed")
    parser.add_argument("--no-corrupt", action="store_true", help="Keep primary superblock magic intact for QA")
    parser.add_argument(
        "--flag",
        default=os.environ.get("CTF_FLAG", "LNMHacks{<conceptual_placeholder>}"),
        help="Flag value (CTF_FLAG env var or --flag)",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_file = args.out_dir / "damaged_volume.img"
    stats = build_image(
        args.flag.encode("utf-8"),
        out_file,
        size_mb=args.size_mb,
        corrupt_header=not args.no_corrupt,
        seed=args.seed,
    )
    _write_sha256(args.out_dir, [out_file])
    print(
        f"02-ghost-superblock: damaged_volume.img={stats['bytes']} bytes "
        f"({stats['blocks']} blocks, {stats['inodes']} inodes, {stats['decoys']} decoys, {stats['fragments']} fragments)"
    )


if __name__ == "__main__":
    main()
