"""Non-destructive in-place BootKeep installer and clean uninstaller."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from bootkeep.grub_gen import generate_grub_cfg
from bootkeep.iso_manager import (
    ISO_DIR_REL,
    MANIFEST_REL,
    load_manifest,
    manifest_to_profiles,
    save_manifest,
)

EFI_BOOT_REL = Path("EFI") / "BOOT"
BACKUP_DIR_REL = Path("BootKeep") / "backup_efi"
GRUB_CFG_REL = Path("BootKeep") / "grub.cfg"


@dataclass
class InstallReport:
    mount_root: Path
    dry_run: bool
    actions: List[str] = field(default_factory=list)
    efi_installed: bool = False
    grub_cfg_path: Optional[Path] = None


def _find_system_grub_efi() -> Optional[Path]:
    """Locate a prebuilt GRUB2 x86_64 EFI binary on the host system, if available."""
    candidates = [
        Path("/usr/lib/grub/x86_64-efi/monolithic/grubx64.efi"),
        Path("/boot/efi/EFI/ubuntu/grubx64.efi"),
        Path("/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def install_in_place(
    mount_root: Path,
    timeout: int = 15,
    dry_run: bool = False,
) -> InstallReport:
    """
    Install BootKeep non-destructively onto an already mounted FAT32 USB partition.

    Zero existing user files are deleted or formatted. If an existing EFI/BOOT
    directory is present, it is backed up to /BootKeep/backup_efi/ first.
    """
    mount_root = mount_root.resolve()
    if not mount_root.exists() or not mount_root.is_dir():
        raise FileNotFoundError(f"Mount path does not exist or is not a directory: {mount_root}")

    report = InstallReport(mount_root=mount_root, dry_run=dry_run)
    efi_dir = mount_root / EFI_BOOT_REL
    backup_dir = mount_root / BACKUP_DIR_REL
    iso_dir = mount_root / ISO_DIR_REL
    grub_cfg_path = mount_root / GRUB_CFG_REL

    # 1. Back up existing EFI/BOOT if present and not yet backed up
    if efi_dir.exists() and any(efi_dir.iterdir()) and not backup_dir.exists():
        report.actions.append(f"Backup existing {EFI_BOOT_REL} -> {BACKUP_DIR_REL}")
        if not dry_run:
            shutil.copytree(efi_dir, backup_dir)

    # 2. Create BootKeep directories
    report.actions.append(f"Ensure directory {ISO_DIR_REL}")
    report.actions.append(f"Ensure directory {EFI_BOOT_REL}")
    if not dry_run:
        iso_dir.mkdir(parents=True, exist_ok=True)
        efi_dir.mkdir(parents=True, exist_ok=True)

    # 3. Ensure manifest exists
    manifest = load_manifest(mount_root)
    manifest["timeout"] = timeout
    report.actions.append(f"Write manifest {MANIFEST_REL}")
    if not dry_run:
        save_manifest(mount_root, manifest)

    # 4. Generate GRUB2 config
    profiles = manifest_to_profiles(manifest)
    cfg_content = generate_grub_cfg(profiles, timeout=timeout)
    report.actions.append(f"Generate GRUB2 loopback config at {GRUB_CFG_REL}")
    report.grub_cfg_path = grub_cfg_path
    if not dry_run:
        grub_cfg_path.write_text(cfg_content, encoding="utf-8")
        # Also write stub EFI/BOOT/grub.cfg pointing to /BootKeep/grub.cfg
        (efi_dir / "grub.cfg").write_text(
            "search --no-floppy --file --set=root /BootKeep/grub.cfg\n"
            "configfile ($root)/BootKeep/grub.cfg\n",
            encoding="utf-8",
        )

    # 5. Install UEFI bootloader binary (grub-mkstandalone or prebuilt grubx64.efi)
    bootx64 = efi_dir / "BOOTX64.EFI"
    grub_mkstandalone = shutil.which("grub-mkstandalone")
    if grub_mkstandalone:
        report.actions.append("Build standalone UEFI bootloader via grub-mkstandalone -> EFI/BOOT/BOOTX64.EFI")
        if not dry_run:
            subprocess.run(
                [
                    grub_mkstandalone,
                    "-O",
                    "x86_64-efi",
                    "-o",
                    str(bootx64),
                    f"boot/grub/grub.cfg={efi_dir / 'grub.cfg'}",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            report.efi_installed = True
    else:
        prebuilt = _find_system_grub_efi()
        if prebuilt:
            report.actions.append(f"Copy UEFI bootloader {prebuilt} -> EFI/BOOT/BOOTX64.EFI")
            if not dry_run:
                shutil.copy2(prebuilt, bootx64)
                report.efi_installed = True
        else:
            report.actions.append(
                "Note: grub-mkstandalone not found; config ready. Install `grub-efi-amd64-bin` to generate BOOTX64.EFI."
            )

    return report


def rebuild_config(mount_root: Path) -> Path:
    """Regenerate /BootKeep/grub.cfg from the current bootkeep.json manifest."""
    mount_root = mount_root.resolve()
    manifest = load_manifest(mount_root)
    profiles = manifest_to_profiles(manifest)
    cfg_content = generate_grub_cfg(profiles, timeout=int(manifest.get("timeout", 15)))
    grub_cfg_path = mount_root / GRUB_CFG_REL
    grub_cfg_path.parent.mkdir(parents=True, exist_ok=True)
    grub_cfg_path.write_text(cfg_content, encoding="utf-8")
    return grub_cfg_path


def uninstall_in_place(mount_root: Path, keep_isos: bool = True, dry_run: bool = False) -> List[str]:
    """
    Cleanly remove BootKeep from a USB partition without touching user data.
    Restores any backed-up EFI/BOOT files if present.
    """
    mount_root = mount_root.resolve()
    actions: List[str] = []
    efi_dir = mount_root / EFI_BOOT_REL
    backup_dir = mount_root / BACKUP_DIR_REL
    bootkeep_dir = mount_root / "BootKeep"

    if backup_dir.exists():
        actions.append(f"Restore backed-up {BACKUP_DIR_REL} -> {EFI_BOOT_REL}")
        if not dry_run:
            if efi_dir.exists():
                shutil.rmtree(efi_dir)
            shutil.copytree(backup_dir, efi_dir)
    elif efi_dir.exists():
        actions.append(f"Remove BootKeep files from {EFI_BOOT_REL}")
        if not dry_run:
            for fname in ("BOOTX64.EFI", "grub.cfg"):
                target = efi_dir / fname
                if target.exists():
                    target.unlink()

    if bootkeep_dir.exists():
        if keep_isos:
            actions.append("Remove BootKeep config/backup while preserving /BootKeep/ISOs")
            if not dry_run:
                for sub in (mount_root / GRUB_CFG_REL, mount_root / MANIFEST_REL):
                    if sub.exists():
                        sub.unlink()
                if backup_dir.exists():
                    shutil.rmtree(backup_dir)
        else:
            actions.append("Remove entire /BootKeep directory (user files outside /BootKeep untouched)")
            if not dry_run:
                shutil.rmtree(bootkeep_dir)

    return actions
