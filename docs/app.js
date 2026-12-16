const translations = {
  tr: {
    nav_features: "Özellikler",
    nav_compare: "Ventoy vs BootKeep",
    nav_quickstart: "Hızlı Başlangıç",
    hero_badge: "Sıfır Format · Açık Kaynak · UEFI Loopback",
    hero_title: "USB'deki verileriniz silinmeden <span>çoklu ISO boot</span> edin.",
    hero_lead:
      "BootKeep, mevcut FAT32 USB belleğinizi biçimlendirmeden doğrudan yerinde (in-place) GRUB2 UEFI önyükleyici kurar. Fotoğraflarınız, belgeleriniz ve yedekleriniz aynen kalır.",
    cta_start: "Hemen Başla",
    cta_github: "GitHub'da İncele",
    features_title: "Neden BootKeep?",
    f1_t: "Sıfır Format (In-Place)",
    f1_d: "Diski yeniden bölümlemez ve biçimlendirmez. Mevcut FAT32 bölümünüze yalnızca EFI/BOOT ve /BootKeep klasörlerini ekler.",
    f2_t: "Güvenli Dry-Run & Rollback",
    f2_d: "Tek bir bayt yazmadan önce --dry-run ile tüm adımları görün. Mevcut EFI dosyaları otomatik yedeklenir ve uninstall ile geri yüklenir.",
    f3_t: "Akıllı Dağıtım Profilleri",
    f3_d: "Ubuntu, Debian, Fedora, Arch, Manjaro ve Kali ISO'larını otomatik tanır; bootkeep.json ile özel çekirdek parametreleri destekler.",
    f4_t: "SHA-256 Bütünlük Doğrulama",
    f4_d: "Eklenen her ISO'nun SHA-256 özetini kaydeder. bootkeep verify ile bozuk veya eksik ISO'ları anında yakalayın.",
    compare_title: "Ventoy vs BootKeep",
    th_feature: "Özellik",
    c1: "Kurulumda USB verilerini koruma",
    c1_v: "Varsayılan olarak formatlar",
    c1_b: "Sıfır format (veriler korunur)",
    c2: "Önizleme modu (--dry-run)",
    c3: "Mevcut EFI yedekleme & geri alma",
    c4: "Dahili SHA-256 ISO doğrulama",
    c5: "Önyükleme mimarisi",
    yes: "Evet",
    qs_title: "Hızlı Başlangıç",
    copy: "Kopyala",
    copied: "Kopyalandı!",
  },
  en: {
    nav_features: "Features",
    nav_compare: "Ventoy vs BootKeep",
    nav_quickstart: "Quick Start",
    hero_badge: "Zero Format · Open Source · UEFI Loopback",
    hero_title: "Multiboot ISO files <span>without wiping</span> your USB data.",
    hero_lead:
      "BootKeep installs a GRUB2 UEFI loopback bootloader in-place onto your existing FAT32 USB drive without formatting. Your photos, docs, and backups stay untouched.",
    cta_start: "Get Started",
    cta_github: "View on GitHub",
    features_title: "Why BootKeep?",
    f1_t: "Zero Format (In-Place)",
    f1_d: "Never repartitions or formats your drive. Simply adds EFI/BOOT and /BootKeep to your existing FAT32 partition.",
    f2_t: "Safe Dry-Run & Rollback",
    f2_d: "Preview every action with --dry-run before writing a single byte. Existing EFI files are backed up and restored on uninstall.",
    f3_t: "Smart Distro Profiles",
    f3_d: "Auto-detects Ubuntu, Debian, Fedora, Arch, Manjaro, and Kali ISOs with custom kernel args via bootkeep.json.",
    f4_t: "SHA-256 Integrity Checks",
    f4_d: "Stores SHA-256 hashes for every ISO added. Catch corrupted or missing images anytime with bootkeep verify.",
    compare_title: "Ventoy vs BootKeep",
    th_feature: "Feature",
    c1: "Preserve USB data on install",
    c1_v: "Formats by default",
    c1_b: "Zero format (data preserved)",
    c2: "Preview mode (--dry-run)",
    c3: "Automatic EFI backup & rollback",
    c4: "Built-in SHA-256 ISO verification",
    c5: "Boot architecture",
    yes: "Yes",
    qs_title: "Quick Start",
    copy: "Copy",
    copied: "Copied!",
  },
};

let currentLang = "tr";

const toggleBtn = document.getElementById("langToggle");
toggleBtn.addEventListener("click", () => {
  currentLang = currentLang === "tr" ? "en" : "tr";
  toggleBtn.textContent = currentLang === "tr" ? "EN" : "TR";
  document.documentElement.lang = currentLang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (translations[currentLang][key]) {
      el.innerHTML = translations[currentLang][key];
    }
  });
});

const copyBtn = document.getElementById("copyBtn");
copyBtn.addEventListener("click", async () => {
  const text = document.getElementById("installCode").innerText;
  await navigator.clipboard.writeText(text);
  copyBtn.textContent = translations[currentLang].copied;
  setTimeout(() => {
    copyBtn.textContent = translations[currentLang].copy;
  }, 1800);
});
