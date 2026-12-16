"""Unit tests for BootKeep."""

import json
import tempfile
import unittest
from pathlib import Path

from bootkeep.cli import main
from bootkeep.detector import parse_lsblk_json
from bootkeep.grub_gen import BootProfile, detect_distro_from_filename, generate_grub_cfg
from bootkeep.installer import install_in_place, uninstall_in_place
from bootkeep.iso_manager import add_iso_file, verify_isos


class TestBootKeep(unittest.TestCase):
    def test_parse_lsblk_usb_only(self):
        sample = json.dumps(
            {
                "blockdevices": [
                    {"name": "nvme0n1", "path": "/dev/nvme0n1", "model": "SSD", "size": 500000000000, "tran": "nvme", "rm": False, "type": "disk"},
                    {
                        "name": "sdb",
                        "path": "/dev/sdb",
                        "model": "SanDisk Ultra",
                        "size": 32212254720,
                        "tran": "usb",
                        "rm": True,
                        "type": "disk",
                        "children": [
                            {
                                "name": "sdb1",
                                "path": "/dev/sdb1",
                                "type": "part",
                                "fstype": "vfat",
                                "size": 32210000000,
                                "mountpoint": "/media/user/SANDISK",
                                "label": "SANDISK",
                                "uuid": "1234-ABCD",
                            }
                        ],
                    },
                ]
            }
        )
        devices = parse_lsblk_json(sample)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].path, "/dev/sdb")
        self.assertIsNotNone(devices[0].primary_fat_partition)
        self.assertEqual(devices[0].primary_fat_partition.mountpoint, "/media/user/SANDISK")

    def test_distro_detection_and_grub_gen(self):
        self.assertEqual(detect_distro_from_filename("ubuntu-24.04-desktop-amd64.iso"), "ubuntu")
        self.assertEqual(detect_distro_from_filename("archlinux-2026.01-x86_64.iso"), "arch")
        self.assertEqual(detect_distro_from_filename("kali-linux-2026.1-live.iso"), "kali")
        self.assertEqual(detect_distro_from_filename("custom-rescue.iso"), "auto")

        cfg = generate_grub_cfg([BootProfile(filename="ubuntu-24.04.iso", label="Ubuntu 24.04")])
        self.assertIn("loopback loop $isofile", cfg)
        self.assertIn("/BootKeep/ISOs/ubuntu-24.04.iso", cfg)

    def test_non_destructive_install_add_verify_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            usb_root = Path(tmp) / "fake_usb"
            usb_root.mkdir()
            # Existing user data that MUST NOT be touched
            user_doc = usb_root / "my_important_notes.txt"
            user_doc.write_text("do not delete me!", encoding="utf-8")

            # Existing EFI/BOOT file to verify backup & restore
            efi_dir = usb_root / "EFI" / "BOOT"
            efi_dir.mkdir(parents=True)
            orig_efi = efi_dir / "ORIGINAL.EFI"
            orig_efi.write_bytes(b"original-efi-bytes")

            # Dry run should not create BootKeep directory
            dry_report = install_in_place(usb_root, dry_run=True)
            self.assertTrue(dry_report.dry_run)
            self.assertFalse((usb_root / "BootKeep").exists())

            # Real install
            report = install_in_place(usb_root, timeout=10, dry_run=False)
            self.assertFalse(report.dry_run)
            self.assertTrue((usb_root / "BootKeep" / "grub.cfg").exists())
            self.assertTrue((usb_root / "BootKeep" / "backup_efi" / "ORIGINAL.EFI").exists())
            self.assertEqual(user_doc.read_text(encoding="utf-8"), "do not delete me!")

            # Add an ISO and verify SHA-256
            src_iso = Path(tmp) / "ubuntu-24.04-live.iso"
            src_iso.write_bytes(b"fake-iso-binary-content-for-testing")
            profile = add_iso_file(usb_root, src_iso, label="Ubuntu Live")
            self.assertEqual(profile.distro, "ubuntu")
            self.assertIsNotNone(profile.sha256)

            results = verify_isos(usb_root)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["status"], "ok")

            # CLI verify command
            rc = main(["verify", str(usb_root)])
            self.assertEqual(rc, 0)

            # Uninstall and confirm user data + original EFI are preserved
            uninstall_in_place(usb_root, keep_isos=False, dry_run=False)
            self.assertEqual(user_doc.read_text(encoding="utf-8"), "do not delete me!")
            self.assertTrue((usb_root / "EFI" / "BOOT" / "ORIGINAL.EFI").exists())
            self.assertFalse((usb_root / "BootKeep").exists())


if __name__ == "__main__":
    unittest.main()
