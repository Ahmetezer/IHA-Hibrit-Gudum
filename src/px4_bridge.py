#!/usr/bin/env python3
"""
PX4 MAVLink & Gazebo Transport Koprusu (px4_bridge.py)
======================================================
- PX4 SITL MAVLink baglantilari (Avci Dron-1: 14540, Hedef Dron-2: 14541)
- Gazebo Harmonic set_pose & kamera abonelikleri (gz.transport13)
- PX4 yatay hiz parametre ayari (MPC_XY_VEL_MAX)
"""

import math
import time
from pymavlink import mavutil
from gz.transport13 import Node
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.image_pb2 import Image
from guidance_core import gps_to_enu


class GazeboBridge:
    """Gazebo /world/final_world/set_pose ve kamera topic aboneliklerini yonetir."""

    def __init__(self, world_name="final_world"):
        self.world = world_name
        self.node = Node()
        self.set_pose_srv = f"/world/{world_name}/set_pose"

    def subscribe_cameras(self, tracker, timeout=35.0):
        t0 = time.monotonic()
        uav_img, obs_img = [], []
        while time.monotonic() - t0 < timeout:
            topics = self.node.topic_list()
            uav_img = [t for t in topics if "x500_mono_cam" in t and t.endswith("/image")]
            obs_img = [t for t in topics if "observer" in t and t.endswith("/image")]
            if uav_img:
                break
            time.sleep(0.5)
        if not uav_img:
            raise RuntimeError(f"UAV kamera topic bulunamadi. Mevcut image topicler: {[t for t in topics if 'image' in t]}")
        self.node.subscribe(Image, uav_img[0], tracker.on_uav_image)
        print(f"[GZ] UAV kamerasina baglandi: {uav_img[0]}", flush=True)
        if obs_img:
            self.node.subscribe(Image, obs_img[0], tracker.on_obs_image)
            print(f"[GZ] Gozlem kamerasina baglandi: {obs_img[0]}", flush=True)

    def set_pose(self, model_name, x, y, z, yaw_enu_rad=0.0, pitch_rad=0.0):
        """Gazebo sahnesindeki bir modeli (arac, gozlem kamerasi, beacon) anlik konumlandirir."""
        p = Pose()
        p.name = model_name
        p.position.x = float(x)
        p.position.y = float(y)
        p.position.z = float(z)
        # Euler (0, pitch, yaw) -> Quaternion
        cy = math.cos(yaw_enu_rad * 0.5)
        sy = math.sin(yaw_enu_rad * 0.5)
        cp = math.cos(pitch_rad * 0.5)
        sp = math.sin(pitch_rad * 0.5)
        p.orientation.w = cy * cp
        p.orientation.x = -sy * sp
        p.orientation.y = cy * sp
        p.orientation.z = sy * cp
        self.node.request(self.set_pose_srv, p, Pose, Boolean, 200)


class Px4Client:
    """Tek bir PX4 araciyla MAVLink Offboard haberlesmesini yonetir."""

    def __init__(self, name, conn_str, sysid):
        self.name = name
        self.sysid = sysid
        print(f"[{name}] MAVLink bekleniyor: {conn_str}", flush=True)
        self.m = mavutil.mavlink_connection(
            conn_str,
            source_system=255,
            source_component=mavutil.mavlink.MAV_COMP_ID_MISSIONPLANNER,
        )
        self.m.wait_heartbeat(timeout=90)
        print(f"[{name}] Baglandi (sys={sysid})", flush=True)

        self.lat = None
        self.lon = None
        self.rel_alt = 0.0
        self.enu_x = 0.0
        self.enu_y = 0.0
        self.vn = 0.0
        self.ve = 0.0
        self.vd = 0.0
        self.yaw_rad = 0.0
        self.sim_time_s = 0.0
        self.armed = False
        self._last_hb = 0.0

    def send_gcs_hb(self):
        now = time.monotonic()
        if now - self._last_hb >= 0.5:
            self.m.mav.heartbeat_send(
                mavutil.mavlink.MAV_TYPE_GCS,
                mavutil.mavlink.MAV_AUTOPILOT_INVALID,
                0, 0, 0,
            )
            self._last_hb = now

    def poll(self):
        self.send_gcs_hb()
        while True:
            msg = self.m.recv_match(blocking=False)
            if msg is None:
                break
            t = msg.get_type()
            if t == "GLOBAL_POSITION_INT" and msg.lat != 0:
                self.sim_time_s = msg.time_boot_ms / 1000.0
                self.lat = msg.lat / 1e7
                self.lon = msg.lon / 1e7
                self.rel_alt = msg.relative_alt / 1000.0
                self.vn = msg.vx / 100.0
                self.ve = msg.vy / 100.0
                self.vd = msg.vz / 100.0
                self.enu_x, self.enu_y = gps_to_enu(self.lat, self.lon)
                if msg.hdg != 65535:
                    self.yaw_rad = math.radians(msg.hdg / 100.0)
            elif t == "ATTITUDE":
                self.sim_time_s = max(self.sim_time_s, msg.time_boot_ms / 1000.0)
                self.yaw_rad = msg.yaw
            elif t == "HEARTBEAT" and msg.get_srcSystem() == self.sysid:
                self.armed = bool(msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)

    def wait_gps(self, timeout=90.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            self.poll()
            if self.lat is not None and abs(self.lat) > 0.1:
                return
            time.sleep(0.05)
        raise TimeoutError(f"{self.name} GPS hazir olmadi.")

    def set_param_float(self, param_name, val):
        self.m.mav.param_set_send(
            self.sysid, 1, param_name.encode("ascii"), float(val),
            mavutil.mavlink.MAV_PARAM_TYPE_REAL32,
        )

    def send_vel_ned(self, vn, ve, vd, yaw_rad):
        type_mask = 0b0000100111000111
        self.m.mav.set_position_target_local_ned_send(
            0, self.sysid, 1,
            mavutil.mavlink.MAV_FRAME_LOCAL_NED,
            type_mask,
            0, 0, 0, vn, ve, vd, 0, 0, 0, yaw_rad, 0,
        )

    def set_offboard(self):
        self.m.mav.command_long_send(
            self.sysid, 1, mavutil.mavlink.MAV_CMD_DO_SET_MODE,
            0, mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED, 6, 0, 0, 0, 0, 0,
        )

    def send_arm(self):
        self.m.mav.command_long_send(
            self.sysid, 1, mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            0, 1, 0, 0, 0, 0, 0, 0,
        )

    def arm_offboard(self, init_yaw=0.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < 1.2:
            self.poll()
            self.send_vel_ned(0, 0, 0, init_yaw)
            time.sleep(0.05)
        t0 = time.monotonic()
        last = 0.0
        while time.monotonic() - t0 < 25.0:
            self.poll()
            if self.armed:
                print(f"[{self.name}] ARM edildi!", flush=True)
                return
            if time.monotonic() - last > 1.0:
                self.set_offboard()
                self.send_arm()
                last = time.monotonic()
            self.send_vel_ned(0, 0, 0, init_yaw)
            time.sleep(0.05)
        raise TimeoutError(f"{self.name} ARM edilemedi.")

    def land(self):
        self.m.mav.command_long_send(
            self.sysid, 1, mavutil.mavlink.MAV_CMD_NAV_LAND,
            0, 0, 0, 0, 0, 0, 0, 0,
        )
