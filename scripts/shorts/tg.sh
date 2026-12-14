#!/bin/bash
# 텔레그램 보내기 (키 파일에서 읽음, 키 값은 출력하지 않음)
#   bash /home/user/shorts/tg.sh msg  "글"
#   bash /home/user/shorts/tg.sh video 파일.mp4 "설명글"
K=/home/user/.keys
if [ ! -s $K/telegram_bot ] || [ ! -s $K/telegram_chat ]; then echo "NO_TELEGRAM_KEYS"; exit 2; fi
B="https://api.telegram.org/bot$(cat $K/telegram_bot)"
C="$(cat $K/telegram_chat)"
if [ "$1" = "video" ]; then
  curl -s "$B/sendVideo" --form-string chat_id="$C" -F video=@"$2" --form-string supports_streaming=true --form-string "caption=$3" | python3 -c "import json,sys;d=json.load(sys.stdin);print('TG_OK' if d.get('ok') else 'TG_FAIL '+str(d.get('description')))"
else
  curl -s "$B/sendMessage" --form-string chat_id="$C" --form-string "text=$2" | python3 -c "import json,sys;d=json.load(sys.stdin);print('TG_OK' if d.get('ok') else 'TG_FAIL '+str(d.get('description')))"
fi
