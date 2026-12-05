#!/bin/sh
cd "$(dirname "$0")/../.." || exit 1
/usr/bin/python3 daily_pilot/scripts/video_diario.py
/usr/bin/python3 daily_pilot/scripts/publicar_video.py
