#!/usr/bin/env bash
# Secilen senaryoyu kendi temiz Gazebo dunyasinda tek basina baslatir.
# Kullanim: ./run_scenario.sh [s1|s2|s3a|s3b|s4|all] [--gui]
set -e

SCENARIO="${1:-s1}"
shift || true

export DISPLAY="${DISPLAY:-:0}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PX4_DIR="${HOME}/PX4-Autopilot"
BUILD_DIR="${PX4_DIR}/build/px4_sitl_default"

stop_sim() {
  pkill -x px4 2>/dev/null || true
  pkill -f 'gz sim --verbose' 2>/dev/null || true
  pkill -f 'gz sim -g' 2>/dev/null || true
  sleep 1
}

run_one() {
  local sc="$1"
  shift || true
  local world=""
  case "$sc" in
    s1)  world="s1_buoy" ;;
    s2)  world="s2_building" ;;
    s3a|s3b) world="s3_car" ;;
    s4)  world="s4_drone" ;;
    *) echo "Gecersiz senaryo: $sc (s1, s2, s3a, s3b, s4 veya all kullanin)"; exit 1 ;;
  esac

  stop_sim
  source "${BUILD_DIR}/gz_env.sh"

  echo "[$sc] Gazebo dunyasi aciliyor: ${world}.sdf"
  gz sim --verbose=1 -r -s "${SCRIPT_DIR}/worlds/${world}.sdf" > "/tmp/gz_${sc}.log" 2>&1 &
  sleep 3
  if [ -z "${HEADLESS}" ]; then
    echo "[$sc] Gazebo 3B penceresi aciliyor..."
    gz sim -g > "/tmp/gz_gui_${sc}.log" 2>&1 &
    sleep 3
  fi

  mkdir -p "${BUILD_DIR}/instance_0" "${BUILD_DIR}/instance_1"

  echo "[$sc] Avci IHA-1 (x500_mono_cam, sysid=1, port 14540) baslatiliyor..."
  (
    cd "${BUILD_DIR}/instance_0"
    PX4_GZ_STANDALONE=1 \
    PX4_GZ_WORLD="${world}" \
    PX4_SYS_AUTOSTART=4010 \
    PX4_SIM_MODEL=gz_x500_mono_cam \
    "${BUILD_DIR}/bin/px4" -i 0 -d "${BUILD_DIR}/etc" > "/tmp/px4_1_${sc}.log" 2>&1
  ) &

  if [ "$sc" = "s4" ]; then
    sleep 4
    echo "[$sc] Yaklasan Hedef IHA-2 (x500, sysid=2, port 14541, 160 m) baslatiliyor..."
    (
      cd "${BUILD_DIR}/instance_1"
      PX4_GZ_STANDALONE=1 \
      PX4_GZ_WORLD="${world}" \
      PX4_SYS_AUTOSTART=4001 \
      PX4_SIM_MODEL=gz_x500 \
      PX4_GZ_MODEL_POSE="160,0,0,0,0,3.14159" \
      PX4_GZ_NO_FOLLOW=1 \
      "${BUILD_DIR}/bin/px4" -i 1 -d "${BUILD_DIR}/etc" > "/tmp/px4_2_${sc}.log" 2>&1
    ) &
  fi

  python3 "${SCRIPT_DIR}/src/scenarios.py" --scenario "$sc" --out-dir "${SCRIPT_DIR}/results" "$@"
}

if [ "$SCENARIO" = "all" ]; then
  for s in s1 s2 s3a s3b s4; do
    run_one "$s" "$@"
    stop_sim
    sleep 1
  done
  echo "Tum senaryolar tamamlandi! Sonuclar: ${SCRIPT_DIR}/results"
else
  trap "stop_sim" EXIT
  run_one "$SCENARIO" "$@"
  echo ""
  echo "Senaryo tamamlandi! Gazebo acik kalacak; kapatmak icin Ctrl+C yapin."
  while true; do sleep 2; done
fi
