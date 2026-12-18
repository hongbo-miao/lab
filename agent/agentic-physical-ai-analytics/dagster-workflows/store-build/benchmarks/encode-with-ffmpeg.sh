#!/usr/bin/env bash
# Re-encode every source video of the dataset with one AV1 encoder, with ingest's settings, through
# the ffmpeg CLI. Prints camera-hours, wall time, CPU-hours, size and mean PSNR as one JSON line.
# Usage: encode-with-ffmpeg.sh <dataset dir> <libsvtav1|av1_nvenc> <parallel jobs>
set -euo pipefail

dataset="$1"
encoder="$2"
jobs="$3"
output="$(mktemp --directory)"
case "${encoder}" in
  libsvtav1) options=(-crf 30 -preset 8) ;;
  av1_nvenc) options=(-rc vbr -cq 30 -preset p5 -forced-idr 1) ;;
  *) echo "Unknown encoder ${encoder}" >&2 && exit 1 ;;
esac
export encoder output
export OPTIONS="${options[*]}"

encode() {
  local name
  name="$(echo "$1" | md5sum | cut --characters=1-12)"
  # shellcheck disable=SC2086
  ffmpeg -v error -nostdin -i "$1" -an -c:v "${encoder}" ${OPTIONS} -pix_fmt yuv420p -g 1000 \
    -force_key_frames 'expr:gte(t,n_forced*1)' "${output}/${name}.mp4"
}
export -f encode

mapfile -t videos < <(find "${dataset}" -name '*.mp4' | sort)
start="$(date +%s.%N)"
# The inner shells expand these
# shellcheck disable=SC2016
cpu="$( { /usr/bin/time --format=%U+%S bash -c \
  'printf "%s\0" "$@" | xargs --null --max-procs='"${jobs}"' --max-args=1 bash -c '"'"'encode "$0"'"'"'' \
  _ "${videos[@]}" ; } 2>&1 >/dev/null | tail -1 | bc)"
wall="$(echo "$(date +%s.%N) - ${start}" | bc)"

seconds=0
for video in "${videos[@]}"; do
  seconds="$(echo "${seconds} + $(ffprobe -v error -show_entries format=duration -of csv=p=0 "${video}")" | bc)"
done
# PSNR on the first 4 videos
psnr=()
for video in "${videos[@]:0:4}"; do
  name="$(echo "${video}" | md5sum | cut --characters=1-12)"
  psnr+=("$(ffmpeg -nostdin -i "${output}/${name}.mp4" -i "${video}" -lavfi psnr -f null - 2>&1 |
    grep --only-matching --perl-regexp 'average:\K[0-9.]+')")
done
python3 -c "
import json, statistics, sys
seconds, wall, cpu = map(float, sys.argv[1:4])
print(json.dumps({
    'tool': 'ffmpeg', 'encoder': sys.argv[4], 'jobs': int(sys.argv[5]), 'videos': int(sys.argv[6]),
    'camera_hours': round(seconds / 3600, 3), 'wall_min': round(wall / 60, 2),
    'cpu_hours_per_camera_hour': round(cpu / seconds, 3),
    'wall_min_per_camera_hour': round(wall / 60 / (seconds / 3600), 2),
    'source_mib': round(int(sys.argv[7]) / 2**20), 'output_mib': round(int(sys.argv[8]) / 2**20),
    'psnr_db': round(statistics.mean(map(float, sys.argv[9:])), 2),
}))" "${seconds}" "${wall}" "${cpu}" "${encoder}" "${jobs}" "${#videos[@]}" \
  "$(du --bytes --total "${videos[@]}" | tail -1 | cut --fields=1)" \
  "$(du --bytes --summarize "${output}" | cut --fields=1)" "${psnr[@]}"
