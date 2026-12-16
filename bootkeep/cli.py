"""Command-line interface for BootKeep."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from bootkeep import __version__
from bootkeep.detector import detect_usb_devices
from bootkeep.installer import install_in_place, rebuild_config, uninstall_in_place
from bootkeep.iso_manager import add_iso_file, verify_isos


def _cmd_list(_args: argparse.Namespace) -> int:
    try:
        devices = detect_usb_devices()
    except Exception as exc:
        print(f"[ERROR] Failed to detect USB devices: {exc}", file=sys.stderr)
        return 1

    if not devices:
        print("No removable USB drives detected.")
        return 0

    print(f"{'DEVICE':<12} {'SIZE':<10} {'MODEL':<28} {'UEFI-READY PARTITION'}")
    print("-" * 76)
    for dev in devices:
        part = dev.primary_fat_partition
        part_str = f"{part.path} ({part.fstype}, {part.mountpoint or 'unmounted'})" if part else "None (needs FAT32)"
        print(f"{dev.path:<12} {f'{dev.size_gb} GB':<10} {dev.model[:26]:<28} {part_str}")
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    mount_root = Path(args.mount)
    report = install_in_place(mount_root, timeout=args.timeout, dry_run=args.dry_run)
    mode = "DRY-RUN" if report.dry_run else "APPLIED"
    print(f"[BootKeep {mode}] Target: {report.mount_root}")
    for action in report.actions:
        print(f"  - {action}")
    if not report.dry_run:
        print("Done! Your existing USB files were NOT touched.")
    return 0


def _cmd_add_iso(args: argparse.Namespace) -> int:
    mount_root = Path(args.mount)
    iso_path = Path(args.iso)
    profile = add_iso_file(
        mount_root=mount_root,
        source_iso=iso_path,
        label=args.label,
        distro=args.distro,
        kernel_args=args.kernel_args,
        compute_hash=not args.no_hash,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        print(f"[DRY-RUN] Would add '{profile.filename}' as '{profile.label}' (distro={profile.distro})")
        return 0

    cfg_path = rebuild_config(mount_root)
    print(f"Added '{profile.filename}' -> {profile.label} (distro={profile.distro})")
    if profile.sha256:
        print(f"SHA-256: {profile.sha256}")
    print(f"Updated GRUB2 config: {cfg_path}")
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    mount_root = Path(args.mount)
    results = verify_isos(mount_root)
    if not results:
        print("No ISOs registered in BootKeep.")
        return 0

    has_error = False
    for r in results:
        status = r["status"].upper()
        if status in {"MISSING", "CORRUPTED"}:
            has_error = True
        print(f"[{status:<10}] {r['filename']}")
    return 1 if has_error else 0


def _cmd_uninstall(args: argparse.Namespace) -> int:
    mount_root = Path(args.mount)
    actions = uninstall_in_place(mount_root, keep_isos=not args.delete_isos, dry_run=args.dry_run)
    mode = "DRY-RUN" if args.dry_run else "APPLIED"
    print(f"[BootKeep Uninstall {mode}] Target: {mount_root}")
    for action in actions:
        print(f"  - {action}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bootkeep",
        description="BootKeep — Non-destructive multiboot USB tool. Boot ISO/IMG files without wiping your USB data.",
    )
    parser.add_argument("--version", action="version", version=f"BootKeep {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List connected USB drives and UEFI-ready partitions")
    p_list.set_defaults(func=_cmd_list)

    p_install = sub.add_parser("install", help="Install BootKeep non-destructively onto a mounted USB partition")
    p_install.add_argument("mount", help="Mount path of the FAT32 USB partition (e.g. /media/user/MYUSB)")
    p_install.add_argument("--timeout", type=int, default=15, help="GRUB menu timeout in seconds (default: 15)")
    p_install.add_argument("--dry-run", action="store_true", help="Preview actions without modifying the USB")
    p_install.set_defaults(func=_cmd_install)

    p_add = sub.add_parser("add-iso", help="Copy an ISO/IMG to the USB and update the boot menu")
    p_add.add_argument("mount", help="Mount path of the USB partition")
    p_add.add_argument("iso", help="Path to the .iso or .img file")
    p_add.add_argument("--label", help="Custom boot menu label")
    p_add.add_argument(
        "--distro",
        default="auto",
        choices=["auto", "ubuntu", "debian", "fedora", "arch", "kali"],
        help="Distro loopback template (default: auto)",
    )
    p_add.add_argument("--kernel-args", default="", help="Extra kernel parameters")
    p_add.add_argument("--no-hash", action="store_true", help="Skip SHA-256 checksum calculation")
    p_add.add_argument("--dry-run", action="store_true", help="Preview without copying")
    p_add.set_defaults(func=_cmd_add_iso)

    p_verify = sub.add_parser("verify", help="Verify SHA-256 integrity of all registered ISOs on the USB")
    p_verify.add_argument("mount", help="Mount path of the USB partition")
    p_verify.set_defaults(func=_cmd_verify)

    p_uninstall = sub.add_parser("uninstall", help="Cleanly remove BootKeep and restore any backed-up EFI files")
    p_uninstall.add_argument("mount", help="Mount path of the USB partition")
    p_uninstall.add_argument("--delete-isos", action="store_true", help="Also delete /BootKeep/ISOs")
    p_uninstall.add_argument("--dry-run", action="store_true", help="Preview without modifying the USB")
    p_uninstall.set_defaults(func=_cmd_uninstall)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
