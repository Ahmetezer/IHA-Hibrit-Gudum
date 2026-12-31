#!/usr/bin/env python3
"""
Rapor gorselleri uretici (generate_report_assets.py)
- Sistem mimari ve durum makinesi diyagramlari
- Her senaryo icin [3. Sahis Gazebo | On Kamera HUD] adim adim kompozit gridler
- Gercek CSV telemetri kayitlarindan yuksek cozunurluklu analiz grafikleri
"""

import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE, "results", "logs")
SHOT_DIR = os.path.join(BASE, "results", "screenshots")
OUT_DIR = os.path.join(BASE, "results", "report_assets")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


def load_csv(name):
    with open(os.path.join(LOG_DIR, name), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {
        "t": [float(r["t"]) for r in rows],
        "ux": [float(r["uav_x"]) for r in rows],
        "uy": [float(r["uav_y"]) for r in rows],
        "uz": [float(r["uav_z"]) for r in rows],
        "tx": [float(r["tgt_x"]) for r in rows],
        "ty": [float(r["tgt_y"]) for r in rows],
        "tz": [float(r["tgt_z"]) for r in rows],
        "dist": [float(r["dist_3d"]) for r in rows],
        "vc": [float(r["vc"]) for r in rows],
        "los": [float(r["los_deg"]) for r in rows],
        "los_rate": [float(r["los_rate_deg_s"]) for r in rows],
        "lock": [int(r["cam_locked"]) for r in rows],
        "err_u": [float(r["cam_err_u"]) for r in rows],
        "mode": [r["mode"] for r in rows],
    }


def make_system_architecture():
    fig, ax = plt.subplots(figsize=(10.5, 4.4), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc="#EAF1F8", ec="#1D4E89", tc="#0E2A47"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.2",
                           facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(p)
        ax.text(x + w/2, y + h - 2.3, title, ha="center", va="top", fontsize=8.8, fontweight="bold", color=tc)
        ax.text(x + w/2, y + (h - 2.6)/2, body, ha="center", va="center", fontsize=7.2, color="#1E293B", linespacing=1.35)

    def arrow(x1, y1, x2, y2, label="", ly=0, color="#334155"):
        a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13,
                            linewidth=1.5, color=color)
        ax.add_patch(a)
        if label:
            ax.text((x1+x2)/2, (y1+y2)/2 + ly, label, ha="center", va="center",
                    fontsize=6.6, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88))

    ax.text(50, 41.8, "Hibrit Koordinat + Kamera Güdüm Sistem Mimarisi (WSL2 Ubuntu 24.04)",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#0E2A47")

    box(2, 23, 21, 14, "Gazebo Harmonic", "4 Bağımsız Dünya:\ns1_buoy, s2_building,\ns3_car, s4_drone\nx500_mono_cam (30 Hz)\n3. Şahıs Gözlem Kamerası", "#E8F4EA", "#2E7D32", "#1B5E20")
    box(2, 5, 21, 13, "PX4 Autopilot SITL", "Uçuş Kontrol & EKF2\nAirframe 4010 / 4001\nOffboard Hız + Yaw\nMAVLink UDP 14540/14541", "#FFF4E5", "#C66900", "#8A4300")
    box(30, 23, 22, 14, "Kamera Algılama (IBVS)", "gz.transport13 Abonelik\nOpenCV HSV + Morfoloji\nKontur & Merkez Hatası\n(err_u, err_v, LOS, λ̇)", "#EAF1F8", "#1D4E89", "#0E2A47")
    box(30, 5, 22, 13, "Telemetri & Köprü", "pymavlink İstemcisi\nGLOBAL_POSITION_INT\nWGS84 ↔ ENU/NED\nset_pose (100 km/h araç)", "#F3EAF8", "#6A1B9A", "#4A148C")
    box(59, 13, 21, 18, "Hibrit Güdüm Çekirdeği", "1. GNSS Orta Menzil\n2. Kamera + GNSS Hibrit\n3. EH GPS-Denied IBVS\n4. Pure Pursuit (s3a)\n5. PN + Lead-Intercept\n(s3b, s4)", "#FCEAEA", "#B71C1C", "#7F0000")
    box(85, 23, 13, 14, "Kayıt & Analiz", "CSV Telemetri\n(20–25 Hz)\nHUD & 3. Şahıs\nPNG Çıktıları", "#ECEFF1", "#455A64", "#263238")
    box(85, 5, 13, 13, "Canlı İzleme", "Gazebo 3B GUI\nOpenCV HUD\n(.cmd Tek-Tık\nBaşlatıcılar)", "#ECEFF1", "#455A64", "#263238")

    arrow(23.7, 30, 29.3, 30, "RGB 1280×960", 1.7, "#2E7D32")
    arrow(23.7, 11.5, 29.3, 11.5, "MAVLink", 1.6, "#C66900")
    arrow(30, 8.2, 23.7, 8.2, "v_N,v_E,v_D,ψ", -1.9, "#B71C1C")
    arrow(52.7, 29, 58.3, 25.5, "LOS, λ̇", 2.0, "#1D4E89")
    arrow(52.7, 12, 58.3, 17, "p, v, d, Vc", -2.9, "#6A1B9A")
    arrow(59, 19.5, 52.7, 15.0, "", 0, "#B71C1C")
    arrow(80.7, 26, 84.3, 29, "", 0, "#455A64")
    arrow(80.7, 18, 84.3, 12, "", 0, "#455A64")

    ax.text(50, 1.8, "Tüm döngüler PX4 simülasyon saatine (time_boot_ms) senkronize çalışarak RTF değişimlerinden bağımsız gerçekçi hız ve zamanlama sağlar.",
            ha="center", va="center", fontsize=7.0, style="italic", color="#475569")
    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "fig_arch_system.png"), dpi=220, facecolor="white")
    plt.close()


def make_fsm_diagram():
    fig, ax = plt.subplots(figsize=(10.5, 3.3), dpi=220)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 32)
    ax.axis("off")

    def node(x, y, w, h, title, sub, fc, ec):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.2",
                           facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(p)
        ax.text(x + w/2, y + h - 2.3, title, ha="center", va="top", fontsize=8.0, fontweight="bold", color="#0F172A")
        ax.text(x + w/2, y + (h - 2.6)/2, sub, ha="center", va="center", fontsize=6.6, color="#334155", linespacing=1.3)

    def arr(x1, y1, x2, y2, lbl="", dy=2.2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, linewidth=1.4, color="#334155"))
        if lbl:
            ax.text((x1+x2)/2, (y1+y2)/2 + dy, lbl, ha="center", va="center", fontsize=6.3, color="#1E293B", fontweight="bold")

    ax.text(50, 29.8, "Hibrit Güdüm ve Elektronik Harp (GPS-Denied) Faz Geçiş Durum Makinesi",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0E2A47")

    node(1.5, 11, 14, 13, "1. KALKIŞ", "ARM + Offboard\nSeyir İrtifası\n(3.5 / 8.5 / 11 / 12 m)", "#E8F4EA", "#2E7D32")
    node(20.5, 11, 17, 13, "2. ORTA MENZİL", "GNSS / Koordinat\nveya PN + Lead\n(s3b: 100 km/h, s4: İHA)", "#EAF1F8", "#1D4E89")
    node(42.5, 11, 16.5, 13, "3. HİBRİT KİLİT", "GNSS + Kamera\nIBVS Yaw/Yanal\nLOS & λ̇ Kontrolü", "#FFF8E1", "#F57F17")
    node(64, 11, 16.5, 13, "4. EH / TERMİNAL", "GPS Kesintisi (s1)\nSadece Pasif Kamera\nPiksel + Alan Oranı", "#FCEAEA", "#C62828")
    node(85.5, 11, 13, 13, "5. STANDOFF", "Güvenli Duruş /\nÖnleme Tamam\n& Otonom İniş", "#ECEFF1", "#37474F")

    arr(16.0, 17.5, 20.0, 17.5, "z ≈ z_ref", 2.0)
    arr(38.0, 17.5, 42.0, 17.5, "CamLock=1\nd < d_cam", 2.7)
    arr(59.5, 17.5, 63.5, 17.5, "d ≤ 24 m\n(Jamming)", 2.7)
    arr(81.0, 17.5, 85.0, 17.5, "d ≤ d_stop\narea ≥ 6.5%", 2.7)

    # Bypass arrow for s2/s3b/s4 (no GPS jamming)
    ax.add_patch(FancyArrowPatch((50.7, 10.4), (92.0, 10.4), connectionstyle="arc3,rad=0.22",
                                 arrowstyle="-|>", mutation_scale=12, linewidth=1.2, linestyle="--", color="#475569"))
    ax.text(71.5, 3.8, "s2, s3b ve s4 senaryolarında GPS kesintisi olmadan doğrudan standoff / önleme fazına geçiş",
            ha="center", va="center", fontsize=6.6, color="#475569", style="italic")

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "fig_arch_fsm.png"), dpi=220, facecolor="white")
    plt.close()


def make_pair_grid(pairs, title, out_name, cols=1):
    """
    Her bir 'pair' (etiket, obs_png, hud_png) ikilisini ayni yukseklikte yan yana
    birlestirip tasmayan, yuksek cozunurluklu bir rapor sekli uretir.
    """
    n = len(pairs)
    row_h = 2.05 if n >= 4 else 2.45
    fig, axes = plt.subplots(n, 2, figsize=(10.2, row_h * n + 0.55), dpi=190,
                             gridspec_kw={"width_ratios": [1.28, 1.0]})
    if n == 1:
        axes = axes.reshape(1, -1)
    fig.suptitle(title, fontsize=10.5, fontweight="bold", color="#0E2A47", y=0.988)

    for idx, (label, obs_file, hud_file) in enumerate(pairs):
        obs_img = Image.open(os.path.join(SHOT_DIR, obs_file))
        hud_img = Image.open(os.path.join(SHOT_DIR, hud_file))

        axes[idx, 0].imshow(obs_img)
        axes[idx, 0].set_title(f"{label} — 3. Şahıs Gazebo", fontsize=8.0, fontweight="bold", color="#1E293B", pad=3)
        axes[idx, 0].set_xticks([]); axes[idx, 0].set_yticks([])
        for sp in axes[idx, 0].spines.values():
            sp.set_edgecolor("#94A3B8"); sp.set_linewidth(0.8)

        axes[idx, 1].imshow(hud_img)
        axes[idx, 1].set_title(f"{label} — Ön Kamera HUD", fontsize=8.0, fontweight="bold", color="#1D4E89", pad=3)
        axes[idx, 1].set_xticks([]); axes[idx, 1].set_yticks([])
        for sp in axes[idx, 1].spines.values():
            sp.set_edgecolor("#1D4E89"); sp.set_linewidth(0.9)

    plt.tight_layout(rect=[0, 0, 1, 0.962], w_pad=0.9, h_pad=0.65)
    plt.savefig(os.path.join(OUT_DIR, out_name), dpi=190, facecolor="white")
    plt.close()


def make_s3_comparison():
    pp = load_csv("s3_pure_pursuit.csv")
    pn = load_csv("s3_pn_camera.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.35), dpi=210)
    # 1) Mesafe - Zaman
    ax1.plot(pp["t"], pp["dist"], color="#C62828", lw=2.0, linestyle="--", label=f"Pure Pursuit (min: {min(pp['dist']):.2f} m)")
    ax1.plot(pn["t"], pn["dist"], color="#1565C0", lw=2.2, label=f"PN + Lead + Kamera (min: {min(pn['dist']):.2f} m)")
    ax1.set_title("100 km/h Araç: Mesafe – Zaman Karşılaştırması", fontsize=9.5, fontweight="bold", color="#0E2A47")
    ax1.set_xlabel("Simülasyon Zamanı (s)", fontsize=8.5)
    ax1.set_ylabel("3B Hedef Mesafesi (m)", fontsize=8.5)
    ax1.grid(True, alpha=0.35, linestyle="--")
    ax1.legend(fontsize=7.8, loc="upper right")

    # 2) Kusbakişi Yorunge
    ax2.plot(pp["tx"], pp["ty"], color="#F59E0B", lw=3.0, alpha=0.8, label="Sarı Araç (100 km/h = 27.78 m/s)")
    ax2.plot(pp["ux"], pp["uy"], color="#C62828", lw=1.9, linestyle="--", label="İHA — Pure Pursuit")
    ax2.plot(pn["ux"], pn["uy"], color="#1565C0", lw=2.2, label="İHA — PN + Lead + Kamera")
    ax2.scatter([0], [0], color="#111827", s=45, zorder=5, label="Kalkış (0, 0)")
    ax2.set_title("Kuşbakışı Yörünge Karşılaştırması (ENU)", fontsize=9.5, fontweight="bold", color="#0E2A47")
    ax2.set_xlabel("Doğu — X (m)", fontsize=8.5)
    ax2.set_ylabel("Kuzey — Y (m)", fontsize=8.5)
    ax2.grid(True, alpha=0.35, linestyle="--")
    ax2.legend(fontsize=7.3, loc="lower left")

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(OUT_DIR, "fig_s3_compare.png"), dpi=210, facecolor="white")
    plt.close()


def make_telemetry_panel():
    s1 = load_csv("s1_buoy.csv")
    s2 = load_csv("s2_building.csv")
    s3 = load_csv("s3_pn_camera.csv")
    s4 = load_csv("s4_drone_intercept.csv")

    fig, axs = plt.subplots(2, 2, figsize=(10.2, 5.2), dpi=210)
    series = [
        ("s1: Duba (EH Jamming)", s1, "#E65100"),
        ("s2: Bina (Standoff)", s2, "#1565C0"),
        ("s3b: 100 km/h Araç (PN)", s3, "#D97706"),
        ("s4: Yaklaşan İHA (Çift PX4)", s4, "#AD1457"),
    ]

    for lbl, d, c in series:
        axs[0, 0].plot(d["t"], d["dist"], color=c, lw=1.8, label=lbl)
        axs[0, 1].plot(d["t"], d["vc"], color=c, lw=1.8, label=lbl)
        axs[1, 0].plot(d["t"], d["los"], color=c, lw=1.5, label=lbl)
        axs[1, 1].plot(d["t"], d["err_u"], color=c, lw=1.5, label=lbl)

    axs[0, 0].set_title("3B Hedef Mesafesi (m)", fontsize=9.0, fontweight="bold")
    axs[0, 0].set_ylabel("Mesafe (m)", fontsize=8.0)
    axs[0, 1].set_title("Kapanma Hızı Vc (m/s)", fontsize=9.0, fontweight="bold")
    axs[0, 1].set_ylabel("Vc (m/s)", fontsize=8.0)
    axs[1, 0].set_title("Kamera LOS Açısı (derece)", fontsize=9.0, fontweight="bold")
    axs[1, 0].set_ylabel("LOS (°)", fontsize=8.0)
    axs[1, 0].set_xlabel("Simülasyon Zamanı (s)", fontsize=8.0)
    axs[1, 1].set_title("Normalize Yatay Piksel Hatası (err_u)", fontsize=9.0, fontweight="bold")
    axs[1, 1].set_ylabel("err_u [-1, +1]", fontsize=8.0)
    axs[1, 1].set_xlabel("Simülasyon Zamanı (s)", fontsize=8.0)

    for ax in axs.flat:
        ax.grid(True, alpha=0.32, linestyle="--")
        ax.tick_params(labelsize=7.5)
    axs[0, 0].legend(fontsize=6.9, loc="upper right")

    plt.tight_layout(pad=0.9)
    plt.savefig(os.path.join(OUT_DIR, "fig_telemetry_panel.png"), dpi=210, facecolor="white")
    plt.close()


def make_trajectories_overview():
    s1 = load_csv("s1_buoy.csv")
    s2 = load_csv("s2_building.csv")
    s3 = load_csv("s3_pn_camera.csv")
    s4 = load_csv("s4_drone_intercept.csv")

    fig, axs = plt.subplots(1, 4, figsize=(10.5, 2.7), dpi=210)
    items = [
        ("s1: Duba (EH Jam)", s1, (140, 0), "#E65100"),
        ("s2: Bina (Standoff)", s2, (150, 40), "#1565C0"),
        ("s3b: 100 km/h Araç", s3, None, "#D97706"),
        ("s4: Yaklaşan İHA", s4, None, "#AD1457"),
    ]
    for ax, (title, d, static_pt, col) in zip(axs, items):
        ax.plot(d["ux"], d["uy"], color=col, lw=2.0, label="Avcı İHA")
        ax.scatter([d["ux"][0]], [d["uy"][0]], color="#111827", s=26, zorder=5, label="Başlangıç")
        if static_pt:
            ax.scatter([static_pt[0]], [static_pt[1]], color="#DC2626", marker="*", s=95, zorder=6, label="Hedef")
        else:
            ax.plot(d["tx"], d["ty"], color="#475569", lw=1.6, linestyle="--", label="Hedef Yolu")
            ax.scatter([d["tx"][-1]], [d["ty"][-1]], color="#DC2626", marker="*", s=85, zorder=6)
        ax.set_title(title, fontsize=8.3, fontweight="bold", color="#0E2A47")
        ax.set_xlabel("X — Doğu (m)", fontsize=7.5)
        ax.set_ylabel("Y — Kuzey (m)", fontsize=7.5)
        ax.tick_params(labelsize=6.8)
        ax.grid(True, alpha=0.35, linestyle="--")
        ax.legend(fontsize=6.2, loc="best")

    plt.tight_layout(pad=0.6)
    plt.savefig(os.path.join(OUT_DIR, "fig_trajectories_overview.png"), dpi=210, facecolor="white")
    plt.close()


if __name__ == "__main__":
    make_system_architecture()
    make_fsm_diagram()
    make_pair_grid(
        [
            ("(a) GNSS Orta Menzil (119.9 m)", "s1_buoy_1_gnss_obs.png", "s1_buoy_1_gnss_hud.png"),
            ("(b) Hibrit Kilit (GNSS + Kamera)", "s1_buoy_2_hybrid_obs.png", "s1_buoy_2_hybrid_hud.png"),
            ("(c) EH GPS-Jamming (13.9 m)", "s1_buoy_3_eh_jam_obs.png", "s1_buoy_3_eh_jam_hud.png"),
            ("(d) Terminal Standoff (5.4 m)", "s1_buoy_4_terminal_obs.png", "s1_buoy_4_terminal_hud.png"),
        ],
        "Senaryo 1 — Duba Yaklaşması: Adım Adım 3. Şahıs Gazebo ve Ön Kamera HUD Görüntüleri",
        "fig_s1_grid.png",
        cols=2,
    )
    make_pair_grid(
        [
            ("(a) GNSS Orta Menzil (~110 m)", "s2_building_1_gnss_obs.png", "s2_building_1_gnss_hud.png"),
            ("(b) Hibrit Kamera Kilidi (~55 m)", "s2_building_2_hybrid_obs.png", "s2_building_2_hybrid_hud.png"),
            ("(c) Terminal Standoff (11.9 m)", "s2_building_4_terminal_obs.png", "s2_building_4_terminal_hud.png"),
        ],
        "Senaryo 2 — Bina Cephe Hedefi: Adım Adım 3. Şahıs Gazebo ve Ön Kamera HUD Görüntüleri",
        "fig_s2_grid.png",
        cols=1,
    )
    make_pair_grid(
        [
            ("(a) s3a — Pure Pursuit Baseline", "s3a_pure_pursuit_obs.png", "s3a_pure_pursuit_hud.png"),
            ("(b) s3b — PN + Lead Orta Menzil", "s3b_car_1_mid_obs.png", "s3b_car_1_mid_hud.png"),
            ("(c) s3b — PN + Kamera Kilidi (39.9 m)", "s3b_car_2_cam_lock_obs.png", "s3b_car_2_cam_lock_hud.png"),
        ],
        "Senaryo 3 — 100 km/h Hareketli Araç: Pure Pursuit vs. PN + Kamera Görünümleri",
        "fig_s3_grid.png",
        cols=1,
    )
    make_pair_grid(
        [
            ("(a) GNSS + PN Orta Menzil (~110 m)", "s4_drone_1_gnss_obs.png", "s4_drone_1_gnss_hud.png"),
            ("(b) Kamera Kilidi (44.6 m, Vc=20.3 m/s)", "s4_drone_2_cam_lock_obs.png", "s4_drone_2_cam_lock_hud.png"),
            ("(c) Terminal Önleme (5.4 m)", "s4_drone_3_close_obs.png", "s4_drone_3_close_hud.png"),
        ],
        "Senaryo 4 — Karşıdan Yaklaşan İHA (Çift PX4): Adım Adım Önleme Görünümleri",
        "fig_s4_grid.png",
        cols=1,
    )
    make_s3_comparison()
    make_telemetry_panel()
    make_trajectories_overview()
    print("ASSETS_OK:", sorted(os.listdir(OUT_DIR)))
