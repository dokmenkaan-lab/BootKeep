"""ISO/IMG management and manifest handling for BootKeep."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from bootkeep.grub_gen import BootProfile, detect_distro_from_filename

MANIFEST_REL = Path("BootKeep") / "bootkeep.json"
ISO_DIR_REL = Path("BootKeep") / "ISOs"


def compute_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute the SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_manifest(mount_root: Path) -> Dict[str, Any]:
    """Load BootKeep manifest from a mounted USB partition."""
    manifest_path = mount_root / MANIFEST_REL
    if not manifest_path.exists():
        return {"version": "1.0.0", "timeout": 15, "profiles": []}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def save_manifest(mount_root: Path, data: Dict[str, Any]) -> Path:
    """Save BootKeep manifest to a mounted USB partition."""
    manifest_path = mount_root / MANIFEST_REL
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest_path


def manifest_to_profiles(data: Dict[str, Any]) -> List[BootProfile]:
    """Convert manifest JSON entries into BootProfile instances."""
    profiles: List[BootProfile] = []
    for item in data.get("profiles", []):
        profiles.append(
            BootProfile(
                filename=item["filename"],
                label=item.get("label", item["filename"]),
                distro=item.get("distro", "auto"),
                kernel_args=item.get("kernel_args", ""),
                sha256=item.get("sha256"),
            )
        )
    return profiles


def add_iso_file(
    mount_root: Path,
    source_iso: Path,
    label: Optional[str] = None,
    distro: str = "auto",
    kernel_args: str = "",
    compute_hash: bool = True,
    dry_run: bool = False,
) -> BootProfile:
    """Copy an ISO/IMG file into /BootKeep/ISOs/ and register it in bootkeep.json."""
    if not source_iso.exists():
        raise FileNotFoundError(f"ISO file not found: {source_iso}")

    iso_dir = mount_root / ISO_DIR_REL
    dest_path = iso_dir / source_iso.name
    resolved_label = label or source_iso.stem
    resolved_distro = distro if distro != "auto" else detect_distro_from_filename(source_iso.name)
    digest = compute_sha256(source_iso) if compute_hash else None

    profile = BootProfile(
        filename=source_iso.name,
        label=resolved_label,
        distro=resolved_distro,
        kernel_args=kernel_args,
        sha256=digest,
    )

    if dry_run:
        return profile

    iso_dir.mkdir(parents=True, exist_ok=True)
    if source_iso.resolve() != dest_path.resolve():
        shutil.copy2(source_iso, dest_path)

    manifest = load_manifest(mount_root)
    existing = [p for p in manifest.get("profiles", []) if p["filename"] != profile.filename]
    existing.append(
        {
            "filename": profile.filename,
            "label": profile.label,
            "distro": profile.distro,
            "kernel_args": profile.kernel_args,
            "sha256": profile.sha256,
        }
    )
    manifest["profiles"] = existing
    save_manifest(mount_root, manifest)
    return profile


def verify_isos(mount_root: Path) -> List[Dict[str, Any]]:
    """Verify SHA-256 checksums of all registered ISOs on the USB drive."""
    manifest = load_manifest(mount_root)
    results: List[Dict[str, Any]] = []
    iso_dir = mount_root / ISO_DIR_REL

    for item in manifest.get("profiles", []):
        iso_path = iso_dir / item["filename"]
        expected = item.get("sha256")
        if not iso_path.exists():
            results.append({"filename": item["filename"], "status": "missing"})
            continue
        if not expected:
            results.append({"filename": item["filename"], "status": "unverified"})
            continue
        actual = compute_sha256(iso_path)
        results.append(
            {
                "filename": item["filename"],
                "status": "ok" if actual == expected else "corrupted",
                "expected": expected,
                "actual": actual,
            }
        )
    return results
