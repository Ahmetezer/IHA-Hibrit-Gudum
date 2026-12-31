#!/usr/bin/env python3
"""
4 Bagimsiz Uzun Menzilli Senaryo Yurutucusu (scenarios.py)
==========================================================
- s1 : Duba (140 m mesafeden GNSS -> Kamera IBVS -> son 24m EH GPS-Denied)
- s2 : Bina (155 m mesafeden GNSS -> Mavi Cephe Kamera IBVS -> 6m Standoff)
- s3a: 100 km/h (27.78 m/s) Hareketli Arac - Pure Pursuit (Baseline)
- s3b: 100 km/h (27.78 m/s) Hareketli Arac - PN + Lead-Intercept + Kamera IBVS
- s4 : 160 m Mesafeden Karsi Rotada Yaklasan 2. IHA - PN + Kamera IBVS
"""

import argparse
import csv
import math
import os
import time
import cv2

from guidance_core import (
    CameraTracker,
    camera_ibvs_velocity,
    proportional_navigation_intercept,
    pure_pursuit_velocity,
)
from px4_bridge import GazeboBridge, Px4Client


class CsvTelemetryLogger:
    def __init__(self, path):
        self.f = open(path, "w", newline="", encoding="utf-8")
        self.w = csv.writer(self.f)
        self.w.writerow([
            "t", "uav_x", "uav_y", "uav_z",
            "tgt_x", "tgt_y", "tgt_z",
            "dist_3d", "vc", "los_deg", "los_rate_deg_s",
            "cam_locked", "cam_err_u", "mode",
        ])

    def log(self, t, ux, uy, uz, tx, ty, tz, dist3, vc, los_deg, los_rate_deg, locked, err_u, mode):
        self.w.writerow([
            f"{t:.3f}", f"{ux:.3f}", f"{uy:.3f}", f"{uz:.3f}",
            f"{tx:.3f}", f"{ty:.3f}", f"{tz:.3f}",
            f"{dist3:.3f}", f"{vc:.3f}", f"{los_deg:.2f}", f"{los_rate_deg:.2f}",
            int(locked), f"{err_u:.4f}", mode,
        ])

    def close(self):
        self.f.close()


def move_observer_for_scene(gz, ux, uy, uz, tx, ty, tz):
    """3. sahis gozlem kamerasini IHA ve hedefi net gorecek aciya yerlestirir."""
    dx, dy = tx - ux, ty - uy
    dist = max(1.0, math.hypot(dx, dy))
    nx, ny = dx / dist, dy / dist
    ox = ux - nx * 12.0 - ny * 10.0
    oy = uy - ny * 12.0 + nx * 10.0
    oz = max(uz, tz) + 6.5
    mx, my, mz = 0.5 * (ux + tx), 0.5 * (uy + ty), 0.5 * (uz + tz)
    yaw = math.atan2(my - oy, mx - ox)
    horiz = max(1.0, math.hypot(mx - ox, my - oy))
    pitch = math.atan2(oz - mz, horiz)
    gz.set_pose("observer_cam", ox, oy, oz, yaw_enu_rad=yaw, pitch_rad=pitch)


def save_shot(res, out_dir, name):
    sdir = os.path.join(out_dir, "screenshots")
    if res.get("hud") is not None:
        cv2.imwrite(os.path.join(sdir, f"{name}_hud.png"), res["hud"])
    if res.get("obs") is not None:
        cv2.imwrite(os.path.join(sdir, f"{name}_obs.png"), res["obs"])


def takeoff_hover(uav, tgt_alt, yaw_rad):
    uav.poll()
    s0 = uav.sim_time_s
    while (uav.sim_time_s - s0) < 15.0:
        uav.poll()
        if abs(tgt_alt - uav.rel_alt) < 0.7:
            uav.send_vel_ned(0, 0, 0, yaw_rad)
            return
        vn, ve, vd, _ = pure_pursuit_velocity(
            (uav.enu_x, uav.enu_y), (0.0, 0.0), uav.rel_alt, tgt_alt, vmax_xy=4.0, vmax_z=3.0
        )
        uav.send_vel_ned(vn, ve, vd, yaw_rad)
        time.sleep(0.05)


def run_static_long_range(
    uav, gz, tracker, out_dir,
    title, profile, tgt_xyz, cruise_alt, standoff_m,
    cam_engage_dist_m, gps_jam_dist_m, csv_name, shot_prefix, show_gui=False,
):
    print(f"\n=== {title} BASLIYOR (Uzak Menzil GNSS -> Kamera) ===", flush=True)
    tracker.reset_los()
    tx, ty, tz = tgt_xyz
    init_yaw = math.atan2(tx - uav.enu_x, ty - uav.enu_y)
    uav.arm_offboard(init_yaw=init_yaw)
    takeoff_hover(uav, cruise_alt, init_yaw)

    logger = CsvTelemetryLogger(os.path.join(out_dir, "logs", csv_name))
    uav.poll()
    sim_t0 = uav.sim_time_s
    last_log = -9.0
    shots = set()
    min_dist = 999.0

    while (uav.sim_time_s - sim_t0) < 45.0:
        uav.poll()
        t_el = uav.sim_time_s - sim_t0
        rx, ry, rz = tx - uav.enu_x, ty - uav.enu_y, tz - uav.rel_alt
        dist_xy = math.hypot(rx, ry)
        dist_3d = math.sqrt(rx * rx + ry * ry + rz * rz)
        min_dist = min(min_dist, dist_3d)
        vc = (uav.vn * (ry / max(dist_xy, 0.1))) + (uav.ve * (rx / max(dist_xy, 0.1)))

        if int(t_el * 10) % 5 == 0:
            move_observer_for_scene(gz, uav.enu_x, uav.enu_y, uav.rel_alt, tx, ty, tz)

        cam_only = (gps_jam_dist_m > 0.0 and dist_xy <= gps_jam_dist_m)
        res = tracker.detect_and_annotate(
            profile,
            {
                "title": title,
                "mode": "TERMINAL [CAM-ONLY / EH JAM]" if cam_only else "MIDCOURSE [GNSS]",
                "dist": dist_3d, "vc": vc, "cam_only": cam_only,
            },
        )

        if cam_only and res["locked"]:
            mode_str = "TERMINAL [CAM-ONLY / EH JAM]"
            v_fwd = max(2.2, min(6.5, 0.35 * dist_xy))
            vn, ve, vd, yaw = camera_ibvs_velocity(uav.yaw_rad, res, v_fwd, uav.rel_alt, tz)
        elif res["locked"] and dist_xy <= cam_engage_dist_m:
            mode_str = "HYBRID [GNSS + CAM LOCK]"
            v_fwd = max(2.8, min(9.5, 0.40 * dist_xy))
            vn, ve, vd, yaw = camera_ibvs_velocity(uav.yaw_rad, res, v_fwd, uav.rel_alt, tz)
        else:
            mode_str = "MIDCOURSE [GNSS]"
            vn, ve, vd, yaw = pure_pursuit_velocity(
                (uav.enu_x, uav.enu_y), (tx, ty), uav.rel_alt, tz, vmax_xy=12.5, vmax_z=2.8
            )

        # Ekran goruntuleri: uzak GNSS, hibrit kilit, EH jam (varsa), terminal varis
        if "gnss" not in shots and 85.0 < dist_xy < 120.0:
            save_shot(res, out_dir, f"{shot_prefix}_1_gnss")
            shots.add("gnss")
        if "hybrid" not in shots and res["locked"] and dist_xy < cam_engage_dist_m:
            save_shot(res, out_dir, f"{shot_prefix}_2_hybrid")
            shots.add("hybrid")
        if "jam" not in shots and cam_only and res["locked"] and dist_xy < 14.0:
            save_shot(res, out_dir, f"{shot_prefix}_3_eh_jam")
            shots.add("jam")

        logger.log(
            t_el, uav.enu_x, uav.enu_y, uav.rel_alt, tx, ty, tz,
            dist_3d, vc, math.degrees(res["los_angle"]), math.degrees(res["los_rate"]),
            res["locked"], res["err_u"], mode_str,
        )

        if dist_xy <= standoff_m or (cam_only and res["locked"] and res["area_ratio"] >= 0.065):
            save_shot(res, out_dir, f"{shot_prefix}_4_terminal")
            uav.send_vel_ned(0, 0, 0, yaw)
            print(f"[{title}] Hedefe ulasildi! Son mesafe={dist_3d:.2f}m, Mod={mode_str}", flush=True)
            break

        uav.send_vel_ned(vn, ve, vd, yaw)
        if t_el - last_log > 2.0:
            print(
                f"  -> t={t_el:4.1f}s | Mesafe={dist_xy:6.1f}m | Vc={vc:4.1f}m/s | "
                f"CamLock={res['locked']} | Mod={mode_str}",
                flush=True,
            )
            last_log = t_el

        if show_gui and res["hud"] is not None:
            cv2.imshow("UAV Camera HUD", cv2.resize(res["hud"], (800, 600)))
            cv2.waitKey(1)
        time.sleep(0.05)

    logger.close()
    uav.land()
    time.sleep(3.0)
    return min_dist


def run_car_long_range(uav, gz, tracker, out_dir, use_pn=True, show_gui=False):
    title = "SENARYO 3B: 100 km/h ARAC [PN+KAMERA]" if use_pn else "SENARYO 3A: 100 km/h ARAC [PURE PURSUIT]"
    print(f"\n=== {title} BASLIYOR (160 m Menzil, 27.78 m/s Arac) ===", flush=True)
    tracker.reset_los()
    csv_name = "s3_pn_camera.csv" if use_pn else "s3_pure_pursuit.csv"
    logger = CsvTelemetryLogger(os.path.join(out_dir, "logs", csv_name))

    car_x = 160.0
    car_y0 = -275.0
    car_vy = 27.778  # 100 km/h
    car_z = 1.4

    init_yaw = math.radians(90.0) if use_pn else math.atan2(car_x, car_y0)
    uav.arm_offboard(init_yaw=init_yaw)
    takeoff_hover(uav, 8.5, init_yaw)

    uav.poll()
    sim_t0 = uav.sim_time_s
    last_log = -9.0
    min_dist = 999.0
    shots = set()

    while (uav.sim_time_s - sim_t0) < 20.0:
        uav.poll()
        t_el = uav.sim_time_s - sim_t0
        car_y = car_y0 + car_vy * t_el
        gz.set_pose("target_car", car_x, car_y, 0.0, yaw_enu_rad=math.pi / 2.0)

        rx, ry = car_x - uav.enu_x, car_y - uav.enu_y
        dist_3d = math.sqrt(rx * rx + ry * ry + (car_z - uav.rel_alt) ** 2)
        min_dist = min(min_dist, dist_3d)

        if int(t_el * 20) % 4 == 0:
            move_observer_for_scene(gz, uav.enu_x, uav.enu_y, uav.rel_alt, car_x, car_y, 2.0)

        if use_pn:
            vn, ve, vd, yaw, vc, omega_z = proportional_navigation_intercept(
                (uav.enu_x, uav.enu_y), (uav.vn, uav.ve),
                (car_x, car_y), (car_vy, 0.0),
                uav.rel_alt, 5.0, N=3.8, vmax_xy=16.5, vmax_z=3.0,
            )
            mode_str = "MIDCOURSE [PN + LEAD]"
        else:
            vn, ve, vd, yaw = pure_pursuit_velocity(
                (uav.enu_x, uav.enu_y), (car_x, car_y), uav.rel_alt, 5.5, vmax_xy=16.5, vmax_z=3.0
            )
            vx_r, vy_r = 0.0 - uav.ve, car_vy - uav.vn
            r_xy = max(0.5, math.hypot(rx, ry))
            vc = -(rx * vx_r + ry * vy_r) / r_xy
            omega_z = (rx * vy_r - ry * vx_r) / (r_xy * r_xy)
            mode_str = "PURE PURSUIT [BASELINE]"

        res = tracker.detect_and_annotate(
            "car",
            {"title": title, "mode": mode_str, "dist": dist_3d, "vc": vc, "cam_only": False},
        )
        if use_pn and res["locked"] and dist_3d < 45.0:
            mode_str = "TERMINAL [PN + CAM LOCK]"
            yaw = uav.yaw_rad + 0.65 * res["los_angle"]

        uav.send_vel_ned(vn, ve, vd, yaw)
        logger.log(
            t_el, uav.enu_x, uav.enu_y, uav.rel_alt, car_x, car_y, car_z,
            dist_3d, vc, math.degrees(res["los_angle"]), math.degrees(omega_z),
            res["locked"], res["err_u"], mode_str,
        )

        if use_pn:
            if "mid" not in shots and 75.0 < dist_3d < 110.0:
                save_shot(res, out_dir, "s3b_car_1_mid")
                shots.add("mid")
            if "lock" not in shots and res["locked"] and dist_3d < 40.0:
                save_shot(res, out_dir, "s3b_car_2_cam_lock")
                shots.add("lock")
            if "close" not in shots and dist_3d < 14.0:
                save_shot(res, out_dir, "s3b_car_3_intercept")
                shots.add("close")
        else:
            if "pp" not in shots and t_el > 8.0:
                save_shot(res, out_dir, "s3a_pure_pursuit")
                shots.add("pp")

        if t_el - last_log > 1.8:
            print(
                f"  -> t={t_el:4.1f}s | Mesafe={dist_3d:6.1f}m | CarY={car_y:6.1f}m | "
                f"Vc={vc:5.1f}m/s | CamLock={res['locked']}",
                flush=True,
            )
            last_log = t_el

        if car_y > 160.0 or (t_el > 6.0 and dist_3d < 5.0):
            break
        if show_gui and res["hud"] is not None:
            cv2.imshow("UAV Camera HUD", cv2.resize(res["hud"], (800, 600)))
            cv2.waitKey(1)
        time.sleep(0.04)

    logger.close()
    print(f"[{title}] Minimum yaklasma mesafesi = {min_dist:.2f} m", flush=True)
    uav.land()
    time.sleep(3.0)
    return min_dist


def run_drone_long_range(uav1, uav2, gz, tracker, out_dir, show_gui=False):
    print("\n=== SENARYO 4: 160 m MESAFEDEN YAKLASAN DRONA ONLEME BASLIYOR ===", flush=True)
    tracker.reset_los()
    logger = CsvTelemetryLogger(os.path.join(out_dir, "logs", "s4_drone_intercept.csv"))

    uav1.arm_offboard(init_yaw=math.radians(90.0))
    uav2.arm_offboard(init_yaw=math.radians(-90.0))

    # Her iki dronu 12 m irtifaya kaldir (aralarinda 160 m mesafe var)
    t_to = time.monotonic()
    while time.monotonic() - t_to < 12.0:
        uav1.poll()
        uav2.poll()
        gz.set_pose("target_drone_beacon", uav2.enu_x, uav2.enu_y, uav2.rel_alt + 0.6)
        vn1, ve1, vd1, _ = pure_pursuit_velocity((uav1.enu_x, uav1.enu_y), (0.0, 0.0), uav1.rel_alt, 12.0, vmax_xy=4.0)
        vn2, ve2, vd2, _ = pure_pursuit_velocity((uav2.enu_x, uav2.enu_y), (160.0, 0.0), uav2.rel_alt, 12.0, vmax_xy=4.0)
        uav1.send_vel_ned(vn1, ve1, vd1, math.radians(90.0))
        uav2.send_vel_ned(vn2, ve2, vd2, math.radians(-90.0))
        if abs(12.0 - uav1.rel_alt) < 0.9 and abs(12.0 - uav2.rel_alt) < 0.9:
            break
        time.sleep(0.05)

    uav1.poll()
    sim_t0 = uav1.sim_time_s
    last_log = -9.0
    min_dist = 999.0
    shots = set()

    while (uav1.sim_time_s - sim_t0) < 25.0:
        uav1.poll()
        uav2.poll()
        t_el = uav1.sim_time_s - sim_t0
        gz.set_pose("target_drone_beacon", uav2.enu_x, uav2.enu_y, uav2.rel_alt + 0.6)

        rx = uav2.enu_x - uav1.enu_x
        ry = uav2.enu_y - uav1.enu_y
        rz = uav2.rel_alt - uav1.rel_alt
        dist_3d = math.sqrt(rx * rx + ry * ry + rz * rz)
        min_dist = min(min_dist, dist_3d)

        if int(t_el * 20) % 4 == 0:
            move_observer_for_scene(gz, uav1.enu_x, uav1.enu_y, uav1.rel_alt, uav2.enu_x, uav2.enu_y, uav2.rel_alt)

        # Hedef IHA-2 karsi rotadan 9.0 m/s ile IHA-1'e dogru gelir (hafif y=+2 m yanal sapma ile)
        vn2, ve2, vd2, yaw2 = pure_pursuit_velocity(
            (uav2.enu_x, uav2.enu_y), (uav1.enu_x, uav1.enu_y + 2.0), uav2.rel_alt, 12.0, vmax_xy=9.0, vmax_z=2.5
        )
        uav2.send_vel_ned(vn2, ve2, vd2, yaw2)

        vn1, ve1, vd1, yaw1, vc, omega_z = proportional_navigation_intercept(
            (uav1.enu_x, uav1.enu_y), (uav1.vn, uav1.ve),
            (uav2.enu_x, uav2.enu_y), (uav2.vn, uav2.ve),
            uav1.rel_alt, uav2.rel_alt, N=4.0, vmax_xy=12.0, vmax_z=2.5,
        )
        mode_str = "MIDCOURSE [PN + COORD]"
        res = tracker.detect_and_annotate(
            "drone",
            {"title": "SENARYO 4: YAKLASAN IHA", "mode": mode_str, "dist": dist_3d, "vc": vc, "cam_only": False},
        )
        if res["locked"]:
            mode_str = "TERMINAL [PN + CAM LOCK]"
            yaw1 = uav1.yaw_rad + 0.75 * res["los_angle"]

        if "mid" not in shots and 80.0 < dist_3d < 120.0:
            save_shot(res, out_dir, "s4_drone_1_gnss")
            shots.add("mid")
        if "lock" not in shots and res["locked"] and dist_3d < 45.0:
            save_shot(res, out_dir, "s4_drone_2_cam_lock")
            shots.add("lock")

        logger.log(
            t_el, uav1.enu_x, uav1.enu_y, uav1.rel_alt,
            uav2.enu_x, uav2.enu_y, uav2.rel_alt,
            dist_3d, vc, math.degrees(res["los_angle"]), math.degrees(omega_z),
            res["locked"], res["err_u"], mode_str,
        )

        if dist_3d <= 5.5:
            save_shot(res, out_dir, "s4_drone_3_close")
            uav1.send_vel_ned(0, 0, -1.5, yaw1)
            uav2.send_vel_ned(0, 0, 0, yaw2)
            print(f"[SENARYO 4] Yaklasan IHA onlendi! Min mesafe={min_dist:.2f}m, Vc={vc:.1f}m/s", flush=True)
            break

        uav1.send_vel_ned(vn1, ve1, vd1, yaw1)
        if t_el - last_log > 1.8:
            print(
                f"  -> t={t_el:4.1f}s | Mesafe={dist_3d:6.1f}m | Vc={vc:4.1f}m/s | "
                f"CamLock={res['locked']} | Mod={mode_str}",
                flush=True,
            )
            last_log = t_el

        if show_gui and res["hud"] is not None:
            cv2.imshow("UAV Camera HUD", cv2.resize(res["hud"], (800, 600)))
            cv2.waitKey(1)
        time.sleep(0.04)

    logger.close()
    uav1.land()
    uav2.land()
    time.sleep(3.0)
    return min_dist


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--scenario", required=True, choices=["s1", "s2", "s3a", "s3b", "s4"])
    p.add_argument("--out-dir", default="/home/ahmet/final_proje/results")
    p.add_argument("--gui", action="store_true")
    args = p.parse_args()

    os.makedirs(os.path.join(args.out_dir, "logs"), exist_ok=True)
    os.makedirs(os.path.join(args.out_dir, "screenshots"), exist_ok=True)

    world_map = {
        "s1": "s1_buoy",
        "s2": "s2_building",
        "s3a": "s3_car",
        "s3b": "s3_car",
        "s4": "s4_drone",
    }

    tracker = CameraTracker()
    gz = GazeboBridge(world_map[args.scenario])
    gz.subscribe_cameras(tracker)

    uav1 = Px4Client("Avci-IHA-1", "udpin:0.0.0.0:14540", sysid=1)
    uav1.wait_gps()
    uav1.set_param_float("MPC_XY_VEL_MAX", 18.0)
    uav1.set_param_float("MPC_XY_CRUISE", 15.0)
    uav1.set_param_float("MPC_ACC_HOR_MAX", 10.0)
    uav1.set_param_float("MPC_ACC_HOR", 8.0)
    uav1.set_param_float("MPC_JERK_AUTO", 20.0)

    if args.scenario == "s1":
        run_static_long_range(
            uav1, gz, tracker, args.out_dir,
            "SENARYO 1: DUBA (140 m)", "buoy", (140.0, 0.0, 2.5),
            cruise_alt=3.5, standoff_m=4.5, cam_engage_dist_m=52.0, gps_jam_dist_m=24.0,
            csv_name="s1_buoy.csv", shot_prefix="s1_buoy", show_gui=args.gui,
        )
    elif args.scenario == "s2":
        run_static_long_range(
            uav1, gz, tracker, args.out_dir,
            "SENARYO 2: BINA (155 m)", "building", (150.0, 40.0, 11.0),
            cruise_alt=11.0, standoff_m=12.0, cam_engage_dist_m=60.0, gps_jam_dist_m=0.0,
            csv_name="s2_building.csv", shot_prefix="s2_building", show_gui=args.gui,
        )
    elif args.scenario == "s3a":
        run_car_long_range(uav1, gz, tracker, args.out_dir, use_pn=False, show_gui=args.gui)
    elif args.scenario == "s3b":
        run_car_long_range(uav1, gz, tracker, args.out_dir, use_pn=True, show_gui=args.gui)
    elif args.scenario == "s4":
        uav2 = Px4Client("Hedef-IHA-2", "udpin:0.0.0.0:14541", sysid=2)
        uav2.wait_gps()
        uav2.set_param_float("MPC_XY_VEL_MAX", 14.0)
        uav2.set_param_float("MPC_ACC_HOR_MAX", 8.0)
        run_drone_long_range(uav1, uav2, gz, tracker, args.out_dir, show_gui=args.gui)


if __name__ == "__main__":
    main()
