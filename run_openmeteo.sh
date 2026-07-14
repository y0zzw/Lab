#!/usr/bin/env bash
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
# ===== 設定區 =====
PYTHON="/usr/bin/python3"
SCRIPT="/home/yu/Projects/importrequests.py"
OUTDIR="/home/yu/Projects/output/openmeteo"

LOGDIR="$SCRIPT_DIR/logs"
TS="$(date +'%Y%m%d_%H%M%S')"
LOG="$LOGDIR/openmeteo_${TS}.log"

mkdir -p "$LOGDIR" "$OUTDIR"

# ===== 執行 =====
$PYTHON "$SCRIPT" --outdir "$OUTDIR" >"$LOG" 2>&1
EC=$?

# ===== Telegram 通知 =====
source "$SCRIPT_DIR/telegram_notify.sh"

if [ $EC -eq 0 ]; then
  LATEST_XLSX="$(ls -t "$OUTDIR"/*.xlsx 2>/dev/null | head -n 1 || true)"
  if [ -n "$LATEST_XLSX" ]; then
    send_tg "✅ Open-Meteo 中壢 14 天預報成功
📄 $(basename "$LATEST_XLSX")
📁 $OUTDIR
🕒 $TS"
  else
    send_tg "⚠️ Open-Meteo 執行成功，但未在 $OUTDIR 找到 .xlsx
🕒 $TS"
  fi
else
  send_tg "❌ Open-Meteo 中壢 14 天預報失敗
Exit code: $EC
🕒 $TS
📄 log: $LOG

$(tail -n 20 "$LOG")"
fi

exit $EC
