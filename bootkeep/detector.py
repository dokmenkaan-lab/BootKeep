"""USB drive and partition detection for BootKeep."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PartitionInfo:
    name: str
    path: str
    fstype: str
    size_bytes: int
    mountpoint: Optional[str] = None
    label: Optional[str] = None
    uuid: Optional[str] = None

    @property
    def is_uefi_ready_fs(self) -> bool:
        """FAT32 / vfat partitions can host EFI/BOOT directly without formatting."""
        return self.fstype.lower() in {"vfat", "fat32", "fat16", "msdos"}


@dataclass
class USBDevice:
    name: str
    path: str
    model: str
    size_bytes: int
    transport: str
    removable: bool
    partitions: List[PartitionInfo] = field(default_factory=list)

    @property
    def size_gb(self) -> float:
        return round(self.size_bytes / (1024**3), 2)

    @property
    def primary_fat_partition(self) -> Optional[PartitionInfo]:
        for part in self.partitions:
            if part.is_uefi_ready_fs:
                return part
        return None


def parse_lsblk_json(raw_json: str) -> List[USBDevice]:
    """Parse `lsblk -J -b -o NAME,PATH,MODEL,SIZE,TRAN,RM,TYPE,FSTYPE,MOUNTPOINT,LABEL,UUID` output."""
    data = json.loads(raw_json)
    devices: List[USBDevice] = []

    for dev in data.get("blockdevices", []):
        if dev.get("type") != "disk":
            continue
        tran = (dev.get("tran") or "").lower()
        rm = bool(dev.get("rm"))
        if tran != "usb" and not rm:
            continue

        partitions: List[PartitionInfo] = []
        for child in dev.get("children", []) or []:
            if child.get("type") != "part":
                continue
            partitions.append(
                PartitionInfo(
                    name=child.get("name", ""),
                    path=child.get("path", ""),
                    fstype=(child.get("fstype") or "").lower(),
                    size_bytes=int(child.get("size") or 0),
                    mountpoint=child.get("mountpoint"),
                    label=child.get("label"),
                    uuid=child.get("uuid"),
                )
            )

        devices.append(
            USBDevice(
                name=dev.get("name", ""),
                path=dev.get("path", ""),
                model=(dev.get("model") or "USB Drive").strip(),
                size_bytes=int(dev.get("size") or 0),
                transport=tran or "usb",
                removable=rm,
                partitions=partitions,
            )
        )

    return devices


def detect_usb_devices() -> List[USBDevice]:
    """Detect connected removable USB drives using lsblk."""
    cmd = [
        "lsblk",
        "-J",
        "-b",
        "-o",
        "NAME,PATH,MODEL,SIZE,TRAN,RM,TYPE,FSTYPE,MOUNTPOINT,LABEL,UUID",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return parse_lsblk_json(result.stdout)
