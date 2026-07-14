#!/usr/bin/env bash

TG_TOKEN="8247665405:AAEixzt-Tk5PWldUa_Mcqlq45t6WNNoJ3-0"
TG_CHAT_ID="8271341311"

send_tg () {
  local MSG="$1"
  curl -s -X POST "https://api.telegram.org/bot${TG_TOKEN}/sendMessage" \
    -d chat_id="${TG_CHAT_ID}" \
    --data-urlencode text="${MSG}" > /dev/null
}

# 如果是「直接執行」且有帶參數，就直接送出
if [ "${1-}" != "" ]; then
  send_tg "$1"
fi
