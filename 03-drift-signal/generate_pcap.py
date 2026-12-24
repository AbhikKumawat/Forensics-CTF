"""Generate a classic libpcap capture with thousands of interleaved background packets
alongside custom-framed UDP stream records (stdlib only).
"""

import argparse
import hashlib
import os
import random
import struct
import time
from pathlib import Path


def _write_sha256(out_dir: Path, files: list[Path]) -> None:
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in files]
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _eth_ip(proto: int, src_ip: bytes, dst_ip: bytes, l4_payload: bytes) -> bytes:
    eth = b"\x02\x00\x00\x00\x00\x02\x02\x00\x00\x00\x00\x01\x08\x00"
    ip_total = 20 + len(l4_payload)
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, ip_total, 1, 0, 64, proto, 0, src_ip, dst_ip)
    return eth + ip + l4_payload


def build_udp(src_ip: bytes, dst_ip: bytes, src_port: int, dst_port: int, payload: bytes) -> bytes:
    udp = struct.pack("!HHHH", src_port, dst_port, 8 + len(payload), 0)
    return _eth_ip(17, src_ip, dst_ip, udp + payload)


def build_tcp(src_ip: bytes, dst_ip: bytes, src_port: int, dst_port: int, seq: int, flags: int, payload: bytes) -> bytes:
    tcp = struct.pack("!HHLLBBHHH", src_port, dst_port, seq, 0, 0x50, flags, 65535, 0, 0)
    return _eth_ip(6, src_ip, dst_ip, tcp + payload)


def encode_frame(seq: int, key: int, data: bytes) -> bytes:
    masked = bytes(b ^ key for b in data)
    return struct.pack("!BBBH", 0xA5, seq, key, len(masked)) + masked


def write_pcap(packets: list[tuple[int, int, bytes]], output_path: Path) -> None:
    # Classic libpcap global header (little-endian, microseconds, LINKTYPE_ETHERNET=1)
    header = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    buf = bytearray(header)
    for ts_sec, ts_usec, frame in packets:
        buf.extend(struct.pack("<IIII", ts_sec, ts_usec, len(frame), len(frame)))
        buf.extend(frame)
    output_path.write_bytes(bytes(buf))


def build_packets(flag: bytes, total_packets: int, seed: int) -> list[tuple[int, int, bytes]]:
    rng = random.Random(seed)
    base_ts = int(time.time()) - 3600
    chunk_size = max(1, (len(flag) + 3) // 4)
    chunks = [flag[i : i + chunk_size] for i in range(0, len(flag), chunk_size)]
    offsets = [420, 1180, 1940, 2710][: len(chunks)]

    packets: list[tuple[int, int, bytes]] = []
    domains = (b"cdn.museum.local", b"metrics.museum.local", b"ntp.museum.local", b"api.museum.local")
    http_paths = (b"/health", b"/static/app.js", b"/catalog/index", b"/api/status")

    # Background interleaved HTTP/DNS/TCP/decoy-UDP traffic.
    bg_count = max(0, total_packets - len(chunks))
    for i in range(bg_count):
        ts_sec = base_ts + rng.randint(0, 3200)
        ts_usec = rng.randint(0, 999999)
        src_ip = bytes((10, 0, rng.randint(1, 5), rng.randint(10, 240)))
        dst_ip = bytes((10, 0, 0, rng.randint(1, 20)))
        kind = i % 4
        if kind == 0:
            # Synthetic DNS-like UDP query
            qname = rng.choice(domains)
            dns_payload = struct.pack("!HHHHHH", i & 0xFFFF, 0x0100, 1, 0, 0, 0) + qname + b"\x00\x00\x01\x00\x01"
            packets.append((ts_sec, ts_usec, build_udp(src_ip, dst_ip, rng.randint(32768, 60000), 53, dns_payload)))
        elif kind == 1:
            # Synthetic HTTP GET over TCP
            req = b"GET " + rng.choice(http_paths) + b" HTTP/1.1\r\nHost: museum.local\r\n\r\n"
            packets.append((ts_sec, ts_usec, build_tcp(src_ip, dst_ip, rng.randint(32768, 60000), 80, i * 120, 0x18, req)))
        elif kind == 2:
            # Synthetic TCP SYN/ACK control chatter
            flags = 0x02 if (i & 1) == 0 else 0x12
            packets.append((ts_sec, ts_usec, build_tcp(src_ip, dst_ip, rng.randint(32768, 60000), 443, i * 64, flags, b"")))
        else:
            # Decoy custom-framed UDP noise (seq=0)
            noise = f"NOISE_{i:05d}".encode("ascii")
            key = rng.randint(1, 254)
            packets.append((ts_sec, ts_usec, build_udp(src_ip, dst_ip, rng.randint(40000, 50000), 9999, encode_frame(0, key, noise))))

    # Target framed stream aligned to unskewed event timestamps.
    keys = (0x3C, 0x5A, 0x2F, 0x71)
    for seq, (offset, chunk) in enumerate(zip(offsets, chunks), start=1):
        frame = encode_frame(seq, keys[(seq - 1) % len(keys)], chunk)
        packets.append((base_ts + offset, 123456, build_udp(bytes((10, 0, 9, 9)), bytes((10, 0, 0, 1)), 41000 + seq, 9999, frame)))

    packets.sort(key=lambda p: (p[0], p[1]))
    return packets


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate competition-ready framed PCAP artifact.")
    parser.add_argument("--out-dir", type=Path, default=Path("dist"), help="Output directory")
    parser.add_argument("--packets", type=int, default=3200, help="Total packets to emit (default: 3200)")
    parser.add_argument("--seed", type=int, default=9917, help="Deterministic RNG seed")
    parser.add_argument(
        "--flag",
        default=os.environ.get("CTF_FLAG", "LNMHacks{<conceptual_placeholder>}"),
        help="Flag value (CTF_FLAG env var or --flag)",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    packets = build_packets(args.flag.encode("utf-8"), args.packets, args.seed)
    out_path = args.out_dir / "capture.pcap"
    write_pcap(packets, out_path)

    files_to_hash = [out_path]
    mem_path = args.out_dir / "memory_timeline.jsonl"
    if mem_path.exists():
        files_to_hash.insert(0, mem_path)
    _write_sha256(args.out_dir, files_to_hash)

    print(
        f"03-drift-signal (pcap): capture.pcap={out_path.stat().st_size} bytes "
        f"({len(packets)} packets)"
    )


if __name__ == "__main__":
    main()
