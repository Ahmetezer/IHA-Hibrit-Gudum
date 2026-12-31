#!/usr/bin/env python3
"""
Koordinat + Kamera Hibrit Gudum Cekirdegi (guidance_core.py)
===========================================================
- WGS84 <-> Lokal ENU/NED koordinat donusumleri
- Gazebo kameradan HSV + Kontur tabanli hedef tespiti & IBVS piksel/LOS hesabi
- Saf Takip (Pure Pursuit), Oransal Seyrusefer (Proportional Navigation - PN)
  ve Kamera-Temelli Terminal Gudum (GPS-Denied / EH Jamming dayanikli) yasalari
"""

import math
import threading
import time
import cv2
import numpy as np

EARTH_RADIUS_M = 6371000.0
HOME_LAT_DEG = 47.397971057728974
HOME_LON_DEG = 8.546163739800146
CAM_HFOV_RAD = 1.74  # mono_cam/model.sdf icindeki horizontal_fov


def enu_to_gps(x_east_m, y_north_m, lat0=HOME_LAT_DEG, lon0=HOME_LON_DEG):
    """Gazebo ENU (x=Dogu, y=Kuzey) metre koordinatini WGS84 (lat, lon) degerine cevirir."""
    dlat = y_north_m / EARTH_RADIUS_M
    dlon = x_east_m / (EARTH_RADIUS_M * math.cos(math.radians(lat0)))
    return lat0 + math.degrees(dlat), lon0 + math.degrees(dlon)


def gps_to_enu(lat_deg, lon_deg, lat0=HOME_LAT_DEG, lon0=HOME_LON_DEG):
    """WGS84 (lat, lon) koordinatini Gazebo ENU (x=Dogu, y=Kuzey) metreye cevirir."""
    y_north = math.radians(lat_deg - lat0) * EARTH_RADIUS_M
    x_east = math.radians(lon_deg - lon0) * EARTH_RADIUS_M * math.cos(math.radians(lat0))
    return x_east, y_north


def clip_vec3(vx, vy, vz, vmax_xy, vmax_z):
    """Yatay ve dikey hiz vektorlerini guvenli sinirlara olcekler."""
    m = math.hypot(vx, vy)
    if m > vmax_xy and m > 1e-6:
        s = vmax_xy / m
        vx *= s
        vy *= s
    vz = max(-vmax_z, min(vmax_z, vz))
    return vx, vy, vz


# Her hedef sinifi icin ayirt edici HSV renk araliklari (OpenCV H:0-180, S:0-255, V:0-255)
HSV_PROFILES = {
    "buoy": [
        ((0, 120, 90), (16, 255, 255)),
        ((165, 120, 90), (180, 255, 255)),
    ],
    "building": [
        ((96, 110, 75), (128, 255, 255)),
    ],
    "car": [
        ((18, 120, 100), (36, 255, 255)),
    ],
    "drone": [
        ((138, 100, 90), (168, 255, 255)),
    ],
}


class CameraTracker:
    """
    Gazebo monokuler kamera goruntusunu isleyerek hedef takibi (IBVS)
    ve canlı HUD gorsellestirmesi yapan sinif.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self.latest_bgr = None
        self.latest_obs_bgr = None
        self.last_frame_time = 0.0
        self.prev_los_x = None
        self.prev_los_t = None
        self.los_rate_x = 0.0

    def on_uav_image(self, msg):
        """Gazebo gz.msgs.Image callback -> BGR numpy dizisi."""
        try:
            arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3))
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
            with self._lock:
                self.latest_bgr = bgr
                self.last_frame_time = time.monotonic()
        except Exception:
            pass

    def on_obs_image(self, msg):
        """3. sahis gozlem kamerasi callback."""
        try:
            arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3))
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
            with self._lock:
                self.latest_obs_bgr = bgr
        except Exception:
            pass

    def reset_los(self):
        self.prev_los_x = None
        self.prev_los_t = None
        self.los_rate_x = 0.0

    def detect_and_annotate(self, profile_key, hud_info):
        """
        Secili hedef renk profiline gore hedefi tespit eder:
        - err_u, err_v in [-1, 1] (goruntu merkezinden normalize sapma)
        - los_angle_rad: yatay kamera bakis acisi hatasi
        - los_rate_rad_s: bakis acisi degisim hizi (lambda_dot)
        - area_ratio: hedefin kadrajdaki alan orani
        """
        with self._lock:
            frame = None if self.latest_bgr is None else self.latest_bgr.copy()
            obs = None if self.latest_obs_bgr is None else self.latest_obs_bgr.copy()

        if frame is None:
            return {
                "locked": False, "err_u": 0.0, "err_v": 0.0,
                "los_angle": 0.0, "los_rate": 0.0, "area_ratio": 0.0,
                "hud": None, "obs": obs,
            }

        h, w = frame.shape[:2]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = np.zeros((h, w), dtype=np.uint8)
        for lo, hi in HSV_PROFILES[profile_key]:
            mask = cv2.bitwise_or(mask, cv2.inRange(hsv, np.array(lo), np.array(hi)))

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        locked = False
        err_u, err_v, los_angle, area_ratio = 0.0, 0.0, 0.0, 0.0
        bbox = None

        if contours:
            best = max(contours, key=cv2.contourArea)
            area = cv2.contourArea(best)
            if area >= 25.0:
                x, y, bw, bh = cv2.boundingRect(best)
                cx = x + bw * 0.5
                cy = y + bh * 0.5
                err_u = (cx - w * 0.5) / (w * 0.5)
                err_v = (cy - h * 0.5) / (h * 0.5)
                los_angle = math.atan(err_u * math.tan(CAM_HFOV_RAD * 0.5))
                area_ratio = area / float(w * h)
                locked = True
                bbox = (x, y, bw, bh, int(cx), int(cy))

                now = time.monotonic()
                if self.prev_los_x is not None and self.prev_los_t is not None:
                    dt = now - self.prev_los_t
                    if dt > 0.02:
                        raw_rate = (los_angle - self.prev_los_x) / dt
                        self.los_rate_x = 0.7 * self.los_rate_x + 0.3 * max(-2.5, min(2.5, raw_rate))
                self.prev_los_x = los_angle
                self.prev_los_t = now

        # Canli HUD cizimi (rapor ekran goruntuleri ve izleme icin)
        hud = frame.copy()
        cv2.line(hud, (w // 2 - 22, h // 2), (w // 2 + 22, h // 2), (220, 220, 220), 2)
        cv2.line(hud, (w // 2, h // 2 - 22), (w // 2, h // 2 + 22), (220, 220, 220), 2)
        if bbox is not None:
            x, y, bw, bh, cx, cy = bbox
            color = (0, 255, 100) if hud_info.get("cam_only") else (0, 220, 255)
            cv2.rectangle(hud, (x, y), (x + bw, y + bh), color, 3)
            cv2.circle(hud, (cx, cy), 6, (0, 0, 255), -1)
            cv2.line(hud, (w // 2, h // 2), (cx, cy), color, 2)
            cv2.putText(
                hud,
                f"LOCK [{profile_key.upper()}] err=({err_u:+.2f},{err_v:+.2f}) area={area_ratio*100:.2f}%",
                (max(10, x), max(30, y - 12)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2,
            )
        else:
            cv2.putText(hud, f"SEARCHING [{profile_key.upper()}]", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 140, 255), 2)

        # Ust bilgi bandi
        cv2.rectangle(hud, (0, 0), (w, 72), (20, 25, 35), -1)
        line1 = f"SENARYO: {hud_info.get('title', '')} | MOD: {hud_info.get('mode', '')}"
        line2 = (
            f"Mesafe: {hud_info.get('dist', 0.0):.1f} m | Vc: {hud_info.get('vc', 0.0):.1f} m/s | "
            f"LOS: {math.degrees(los_angle):+.1f} deg | LOS_rate: {math.degrees(self.los_rate_x):+.1f} deg/s"
        )
        cv2.putText(hud, line1, (16, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2)
        cv2.putText(hud, line2, (16, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (140, 235, 255), 2)

        return {
            "locked": locked,
            "err_u": err_u,
            "err_v": err_v,
            "los_angle": los_angle,
            "los_rate": self.los_rate_x,
            "area_ratio": area_ratio,
            "hud": hud,
            "obs": obs,
        }


def pure_pursuit_velocity(uav_enu, tgt_enu, uav_alt, tgt_alt, vmax_xy=15.0, vmax_z=3.0):
    """
    Saf Takip (Pure Pursuit) Gudum Yasasi:
    Dogrudan hedefin anlik konumuna dogru maksimum hizda yonelir.
    (Yuksek hizli hedeflerde kuyruk takibine dusup yakalayamama sinirini gosterir.)
    """
    dx = tgt_enu[0] - uav_enu[0]  # Dogu (E)
    dy = tgt_enu[1] - uav_enu[1]  # Kuzey (N)
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return 0.0, 0.0, 0.0, 0.0
    speed = min(vmax_xy, max(2.0, 1.5 * dist))
    vn = speed * (dy / dist)
    ve = speed * (dx / dist)
    vd = -max(-vmax_z, min(vmax_z, 1.3 * (tgt_alt - uav_alt)))
    yaw = math.atan2(dx, dy)  # NED yaw (Kuzey=0, Dogu=+pi/2)
    return vn, ve, vd, yaw


def proportional_navigation_intercept(
    uav_enu, uav_vel_ne, tgt_enu, tgt_vel_ne, uav_alt, tgt_alt,
    N=3.8, vmax_xy=16.5, vmax_z=3.5
):
    """
    Oransal Seyrusefer (Proportional Navigation - PN) + Lead-Intercept Gudumu:
    - Kapanma hizi Vc = -(r . v_rel) / |r|
    - LOS donme hizi Omega = (r x v_rel) / |r|^2
    - Yanal PN ivmesi a_pn = N * Vc * (Omega x r_hat)
    - Hedefin gelecekteki t_go konumuna onleme vektoru ile birlestirilerek
      100 km/h arac ve karsidan gelen dron gibi hizli hedefleri karsilar.
    """
    rx = tgt_enu[0] - uav_enu[0]   # Dogu
    ry = tgt_enu[1] - uav_enu[1]   # Kuzey
    r = math.hypot(rx, ry)
    if r < 0.5:
        return 0.0, 0.0, 0.0, math.atan2(rx, ry), 0.0, 0.0

    # Goreli hiz (hedef - IHA) ENU sirasinda (vE, vN)
    vx_rel = tgt_vel_ne[1] - uav_vel_ne[1]
    vy_rel = tgt_vel_ne[0] - uav_vel_ne[0]

    vc = -(rx * vx_rel + ry * vy_rel) / r
    omega_z = (rx * vy_rel - ry * vx_rel) / (r * r)  # rad/s (LOS donme hizi)

    # Kesisme noktasi (Lead-Intercept) tahmini
    t_go = min(8.0, r / max(vmax_xy, vc, 6.0))
    pred_x = tgt_enu[0] + tgt_vel_ne[1] * t_go * 0.88
    pred_y = tgt_enu[1] + tgt_vel_ne[0] * t_go * 0.88

    dx_p = pred_x - uav_enu[0]
    dy_p = pred_y - uav_enu[1]
    dp = max(0.5, math.hypot(dx_p, dy_p))
    base_ve = vmax_xy * (dx_p / dp)
    base_vn = vmax_xy * (dy_p / dp)

    # Yanal PN duzeltme terimi: a_pn = N * max(Vc, 8) * omega_z (r_hat'e dik)
    # ENU'da omega_z x r_hat = (-ry/r, rx/r) * omega_z
    a_pn_mag = N * max(abs(vc), 8.0) * omega_z
    pn_dt = 0.28
    ve_cmd = base_ve + a_pn_mag * (-ry / r) * pn_dt
    vn_cmd = base_vn + a_pn_mag * (rx / r) * pn_dt

    vn_cmd, ve_cmd, vd_cmd = clip_vec3(
        vn_cmd, ve_cmd, -1.4 * (tgt_alt - uav_alt), vmax_xy, vmax_z
    )
    yaw = math.atan2(rx, ry)  # Kamerayi hedefe cevir
    return vn_cmd, ve_cmd, vd_cmd, yaw, vc, omega_z


def camera_ibvs_velocity(uav_yaw_rad, cam_res, target_speed_fwd, uav_alt, target_alt_or_v=None):
    """
    Saf Kamera (Image-Based Visual Servoing - IBVS) Gudumu (GPS-Denied / Terminal):
    - Yatay piksel hatasi (err_u) ile burun acisina (yaw) ve yanal hiza PN/P duzeltmesi uygular.
    - Dikey piksel hatasi (err_v) veya bilinen irtifa ile yukseklik hizini ayarlar.
    """
    err_u = cam_res["err_u"]
    err_v = cam_res["err_v"]
    los_angle = cam_res["los_angle"]
    los_rate = cam_res["los_rate"]

    # Kamera yaw duzeltmesi + yanal PN benzeri hiz bileseni
    desired_yaw = uav_yaw_rad + 0.85 * los_angle
    # Ileri + yanal hiz (govde cercevesinden NED'e donusum)
    v_fwd = target_speed_fwd
    v_right = max(-4.0, min(4.0, 5.5 * err_u + 1.8 * los_rate))

    vn = v_fwd * math.cos(desired_yaw) - v_right * math.sin(desired_yaw)
    ve = v_fwd * math.sin(desired_yaw) + v_right * math.cos(desired_yaw)

    if target_alt_or_v is not None:
        vd = -max(-2.2, min(2.2, 1.3 * (target_alt_or_v - uav_alt)))
    else:
        # Kamera dikey piksel hatasindan irtifa takibi (err_v > 0 ise hedef asagida -> alcal)
        vd = max(-1.8, min(1.8, 2.2 * err_v))

    return vn, ve, vd, desired_yaw
