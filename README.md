# Koordinat ve Kamera Hibrit Güdümlü Otonom İHA Yaklaşma & Önleme Simülasyonu

Bu proje, MSÜ Alparslan Savunma Bilimleri ve Millî Güvenlik Enstitüsü **İnsansız Hava Sistemleri Teknolojisi** dersi final projesi kapsamında **PX4 SITL (`gz_x500_mono_cam`) + Gazebo Harmonic** ortamında geliştirilmiştir.

Dört farklı hedef senaryosu **birbirinden bağımsız Gazebo dünyalarında** ve **uzak menzilden (`140–160 m`)** başlatılarak hem **GNSS/Koordinat (Orta Menzil)** hem de **Monoküler Kamera IBVS + Oransal Seyrüsefer (Terminal)** güdümünün etkinliği değerlendirilmektedir.

## Senaryolar

| Kod | Dünya Dosyası | Senaryo | Başlangıç Mesafesi | Uygulanan Güdüm & Öne Çıkan Özellik |
| :--- | :--- | :--- | :---: | :--- |
| `s1` | `worlds/s1_buoy.sdf` | **Duba Yaklaşması** | `140 m` | GNSS Orta Menzil $\rightarrow$ Kamera Hibrit $\rightarrow$ **Son 24 m EH GPS-Jamming (Sadece Kamera IBVS)** |
| `s2` | `worlds/s2_building.sdf` | **Bina Cephe Hedefi** | `155 m` | GNSS Orta Menzil $\rightarrow$ Mavi Cephe Hedefine Kamera IBVS $\rightarrow$ 6 m Standoff |
| `s3a` | `worlds/s3_car.sdf` | **100 km/h Araç (Baseline)** | `160 m` | **Saf Takip (Pure Pursuit)** — Hızlı hedefte başarısızlık/gecikme kanıtı |
| `s3b` | `worlds/s3_car.sdf` | **100 km/h Araç (Önleme)** | `160 m` | **Oransal Seyrüsefer (PN) + Lead-Intercept + Kamera IBVS** ile kesişme |
| `s4` | `worlds/s4_drone.sdf` | **Karşıdan Yaklaşan İHA** | `160 m` | Çift PX4 (`sysid 1 & 2`) + yüksek kapanma hızlı **PN + Kamera IBVS** |

## Klasör Yapısı

```text
final proje/
├── README.md
├── requirements.txt
├── .gitignore
├── .gitattributes
├── run_scenario.sh             # Tek senaryo veya tümünü çalıştırma betiği
├── worlds/
│   ├── s1_buoy.sdf
│   ├── s2_building.sdf
│   ├── s3_car.sdf
│   └── s4_drone.sdf
├── src/
│   ├── guidance_core.py        # Koordinat dönüşümü, Kamera HSV+IBVS, Pure Pursuit & PN
│   ├── px4_bridge.py           # MAVLink Offboard ve Gazebo Transport köprüsü
│   └── scenarios.py            # 4 bağımsız senaryo yürütücüsü ve CSV/ekran görüntüsü kaydı
└── results/
    ├── logs/                   # Senaryo telemetri CSV dosyaları
    └── screenshots/            # Ön kamera HUD ve 3. şahıs Gazebo ekran görüntüleri
```

## Kurulum ve Çalıştırma (WSL2 Ubuntu 24.04)

1. Python bağımlılıklarını kurun:
   ```bash
   pip install -r requirements.txt
   ```
2. İstediğiniz senaryoyu kendi temiz Gazebo dünyasında başlatın:
   ```bash
   chmod +x run_scenario.sh src/*.py
   ./run_scenario.sh s1        # Sadece Duba senaryosu (veya s2, s3a, s3b, s4)
   ./run_scenario.sh s3b --gui # Canlı OpenCV Kamera HUD penceresi ile
   ./run_scenario.sh all       # Tüm senaryoları sırayla çalıştırır
   ```
