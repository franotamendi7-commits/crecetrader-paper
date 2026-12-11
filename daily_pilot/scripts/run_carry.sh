#!/usr/bin/env bash
# Regenera el paper de carry y el tablero. Solo paper (sin dinero real).
set -euo pipefail
cd "$(dirname "$0")/../.."   # -> YouTubeTradingAgent
python3 daily_pilot/scripts/carry_agent.py --start 2021-01 --end 2026-11 --capital 500
python3 daily_pilot/scripts/render_carry_tablero.py
echo "Tablero: daily_pilot/dashboard/tablero_carry.html"