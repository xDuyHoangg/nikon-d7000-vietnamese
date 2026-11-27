#!/usr/bin/env python3
"""Stock firmware backup, SD-card staging, and CRC/SHA-256 verification CLI for Nikon D7000 v1.05."""

from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys
import tempfile

from unpack_nikon import unpack_nikon_firmware

EXPECTED_PKG_SIZE = 9437314
STOCK_SHA256 = "a100e3299c8679bdbd04be97a5dfbe73cfcecc8a84eb131b7fb677552fd7c831"
SD_FIRMWARE_NAME = "D7000_0105.bin"

ROOT = pathlib.Path(__file__).resolve().parent
STOCK_A_PATH = ROOT / "D7000Update" / "unpacked" / "a750010400.bin"
BACKUP_DIR = ROOT / "D7000Update" / "vietnamese" / "recovery_stock"

TARGETS: dict[str, tuple[str, pathlib.Path]] = {
    "stock": ("STOCK", ROOT / "D7000Update" / "D7000_0105.bin"),
    "canary": ("VI_CANARY", ROOT / "D7000Update" / "vietnamese" / "D7000_0105_VI_CANARY.bin"),
    "safe": ("VI_SAFE", ROOT / "D7000Update" / "vietnamese" / "D7000_0105_VI_SAFE.bin"),
    "mod": ("VI_MOD", ROOT / "D7000Update" / "vietnamese" / "D7000_0105_VI_MOD.bin"),
}


def sha256_file(path: pathlib.Path) -> str:
    """Compute hex SHA-256 of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def verify_package(pkg_path: pathlib.Path, orig_a: bytes) -> dict:
    """Verify package size, container CRCs, and unmodified a750010400.bin."""
    if not pkg_path.is_file():
        raise FileNotFoundError(f"Firmware package not found: {pkg_path}")
    size = pkg_path.stat().st_size
    if size != EXPECTED_PKG_SIZE:
        raise ValueError(f"{pkg_path}: size {size} != expected {EXPECTED_PKG_SIZE}")

    digest = sha256_file(pkg_path)
    with tempfile.TemporaryDirectory() as td:
        td_path = pathlib.Path(td)
        res = unpack_nikon_firmware(pkg_path, td_path)
        if not res.get("package_crc_ok"):
            raise ValueError(f"{pkg_path}: package CRC16 check failed")
        a_path = td_path / "a750010400.bin"
        if not a_path.is_file() or a_path.read_bytes() != orig_a:
            raise ValueError(f"{pkg_path}: a750010400.bin missing or modified")

    return {
        "path": pkg_path,
        "size": size,
        "sha256": digest,
        "package_crc16": res["package_crc16"],
        "entries": res["entries"],
    }


def _load_orig_a() -> bytes:
    if not STOCK_A_PATH.is_file():
        raise FileNotFoundError(f"Stock A-firmware missing: {STOCK_A_PATH}")
    return STOCK_A_PATH.read_bytes()


def cmd_backup(allow_missing: bool = False) -> int:
    """Verify stock firmware, lock a clean recovery copy, and write SHA256SUMS.txt."""
    orig_a = _load_orig_a()
    _, stock_src = TARGETS["stock"]
    stock_info = verify_package(stock_src, orig_a)
    if stock_info["sha256"] != STOCK_SHA256:
        raise ValueError(
            f"Stock firmware SHA-256 mismatch: {stock_info['sha256']} != {STOCK_SHA256}"
        )

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_bin = BACKUP_DIR / SD_FIRMWARE_NAME
    raw_stock = stock_src.read_bytes()
    with backup_bin.open("wb") as f:
        f.write(raw_stock)
        f.flush()
        os.fsync(f.fileno())

    backup_info = verify_package(backup_bin, orig_a)
    if backup_info["sha256"] != STOCK_SHA256:
        raise ValueError("Stock backup readback SHA-256 mismatch")

    lines = [
        "# Nikon D7000 v1.05 Firmware Recovery Checksums",
        f"# Expected size: {EXPECTED_PKG_SIZE} bytes",
        "",
    ]
    for key in ("stock", "canary", "safe", "mod"):
        role, path = TARGETS[key]
        if not path.is_file():
            if allow_missing and key != "stock":
                lines.append(f"# MISSING [{role}] {path.name}")
                continue
            raise FileNotFoundError(f"Expected firmware build missing: {path}")
        info = verify_package(path, orig_a)
        lines.append(
            f"{info['sha256']}  {path.name}  # role={role} size={info['size']} crc16={info['package_crc16']}"
        )
        print(f"[OK] {role:<9} {path.name:<28} crc16={info['package_crc16']} sha256={info['sha256'][:16]}...")

    sums_path = BACKUP_DIR / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[BACKUP OK] Stock locked at {backup_bin} (sha256={STOCK_SHA256[:16]}...)")
    print(f"[MANIFEST]  Wrote {sums_path}")
    return 0


def cmd_stage(target: str, sd_root: pathlib.Path, force: bool = False) -> int:
    """Verify source firmware, write it safely to SD root as D7000_0105.bin, and read back to verify."""
    if not sd_root.is_dir():
        raise NotADirectoryError(f"SD root directory does not exist: {sd_root}")

    orig_a = _load_orig_a()
    role, src_path = TARGETS[target]
    src_info = verify_package(src_path, orig_a)
    if target == "stock" and src_info["sha256"] != STOCK_SHA256:
        raise ValueError(f"Stock source SHA-256 mismatch: {src_info['sha256']}")

    other_bins = [
        p.name
        for p in sorted(sd_root.iterdir())
        if p.is_file() and p.suffix.lower() == ".bin" and p.name.lower() != SD_FIRMWARE_NAME.lower()
    ]
    if other_bins and not force:
        raise RuntimeError(
            f"Refusing to stage while other .bin files exist in {sd_root}: {other_bins}. "
            "Remove them or pass --force."
        )

    dst_path = sd_root / SD_FIRMWARE_NAME
    data = src_path.read_bytes()
    with dst_path.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

    dst_info = verify_package(dst_path, orig_a)
    if dst_info["sha256"] != src_info["sha256"]:
        raise ValueError(
            f"SD readback verification FAILED: {dst_info['sha256']} != {src_info['sha256']}"
        )

    print(
        f"[STAGE OK] Wrote {role} -> {dst_path} "
        f"(size={dst_info['size']}B, crc16={dst_info['package_crc16']}, sha256={dst_info['sha256'][:16]}...)"
    )
    return 0


def cmd_verify_sd(sd_root: pathlib.Path) -> int:
    """Inspect and verify D7000_0105.bin on an SD card root directory."""
    if not sd_root.is_dir():
        raise NotADirectoryError(f"SD root directory does not exist: {sd_root}")

    sd_bin = sd_root / SD_FIRMWARE_NAME
    orig_a = _load_orig_a()
    info = verify_package(sd_bin, orig_a)

    known: dict[str, str] = {}
    for key, (role, path) in TARGETS.items():
        if path.is_file():
            known[sha256_file(path)] = role
    known.setdefault(STOCK_SHA256, "STOCK")

    matched_role = known.get(info["sha256"], "UNKNOWN")
    print(
        f"[SD VERIFY OK] {sd_bin}: build={matched_role} size={info['size']}B "
        f"crc16={info['package_crc16']} sha256={info['sha256']}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Nikon D7000 v1.05 stock backup, SD staging, and CRC/SHA-256 verifier."
    )
    sub = parser.add_subparsers(dest="command")

    p_bak = sub.add_parser("backup", help="Verify builds and create stock recovery backup + SHA256SUMS.txt")
    p_bak.add_argument("--allow-missing", action="store_true", help="Allow missing VI_* builds")

    p_stage = sub.add_parser("stage", help="Stage a verified firmware build onto SD root as D7000_0105.bin")
    p_stage.add_argument("target", choices=tuple(TARGETS.keys()), help="Firmware variant to stage")
    p_stage.add_argument("sd_root", type=pathlib.Path, help="SD card root path (e.g. E:\\)")
    p_stage.add_argument("--force", action="store_true", help="Ignore other .bin files in sd_root")

    p_ver = sub.add_parser("verify-sd", help="Verify D7000_0105.bin on SD root and identify build")
    p_ver.add_argument("sd_root", type=pathlib.Path, help="SD card root path (e.g. E:\\)")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None or args.command == "backup":
        return cmd_backup(allow_missing=getattr(args, "allow_missing", False))
    if args.command == "stage":
        return cmd_stage(args.target, args.sd_root, force=args.force)
    if args.command == "verify-sd":
        return cmd_verify_sd(args.sd_root)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

