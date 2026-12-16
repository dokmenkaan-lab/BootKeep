# BootKeep

**Verilerinizi silmeden USB'den boot edin.** / **Boot ISO & IMG files from your USB drive without wiping your existing data.**

🌐 **Website:** https://dokmenkaan-lab.github.io/bootkeep/

## Neden BootKeep? (Ventoy'dan Farkı Nedir?)

Ventoy varsayılan kurulumda USB belleği tamamen biçimlendirip (formatlayıp) kendi bölüm tablosunu oluşturur. **BootKeep** ise farklı bir yaklaşım sunar:

- **Sıfır Format (In-Place UEFI):** Mevcut FAT32 USB belleğinizdeki dosya ve klasörlere dokunmadan, yalnızca `EFI/BOOT` ve `/BootKeep` klasörlerini ekleyerek boot edilebilir hale getirir.
- **Otomatik Yedekleme & Temiz Kaldırma (Rollback):** USB'nizde önceden `EFI/BOOT` varsa `/BootKeep/backup_efi/` altına yedekler; `bootkeep uninstall` ile her şeyi eski haline döndürür.
- **Güvenli Önizleme (`--dry-run`):** USB'ye tek bir bayt yazmadan önce yapılacak tüm işlemleri görmenizi sağlar.
- **Akıllı GRUB2 Loopback Profilleri:** Ubuntu, Debian, Fedora, Arch, Manjaro, Kali ve genel `loopback.cfg` destekli ISO'ları otomatik tanır, `bootkeep.json` üzerinden özel çekirdek parametreleri (`--kernel-args`) eklemenize izin verir.
- **SHA-256 Bütünlük Kontrolü:** `bootkeep verify` ile USB'deki tüm ISO dosyalarının bozulup bozulmadığını tek komutla doğrular.

## Kurulum

```bash
git clone https://github.com/dokmenkaan-lab/bootkeep.git
cd bootkeep
pip install -e .
```

> UEFI `BOOTX64.EFI` oluşturmak için Linux sisteminizde `grub-efi-amd64-bin` (veya `grub2-efi-x64`) paketinin kurulu olması önerilir.

## Kullanım

```bash
# 1. Bağlı USB bellekleri listele
bootkeep list

# 2. Önce dry-run ile kontrol et (verilere dokunmaz)
bootkeep install /media/user/MYUSB --dry-run

# 3. Verileri silmeden kur
bootkeep install /media/user/MYUSB

# 4. ISO ekle (otomatik dağıtım algılama + SHA-256)
bootkeep add-iso /media/user/MYUSB ~/Downloads/ubuntu-24.04.iso --label "Ubuntu 24.04"

# 5. ISO bütünlüğünü doğrula
bootkeep verify /media/user/MYUSB

# 6. İstediğinde verilerine dokunmadan kaldır
bootkeep uninstall /media/user/MYUSB
```

## Lisans

MIT License
