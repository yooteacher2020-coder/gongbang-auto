# 쇼핑쇼츠 무료 제작 도구 (새벽 예약 작업용)

Higgsfield 샌드박스에서 씁니다. 샌드박스에 없으면 이 폴더를 받아 `/home/user/shorts/` 에 둡니다.
키 값은 이 저장소에 두지 않습니다. 키는 샌드박스 `/home/user/.keys/` 파일에만 있습니다.

- `setup.py` : 글꼴·음성(edge-tts)·무료 AI 도구(gradio_client)를 없을 때만 준비
- `make.py stock|ai|build|check <작업폴더>` : 무료 실사 영상(Mixkit) → 무료 AI 사진·영상(FLUX Kontext, Wan 2.2) → 54번 형식 쇼츠 완성
- `tg.sh` : 키 파일을 읽어 텔레그램으로 글·영상 보내기

## coupang.py
쿠팡 파트너스 API 도우미(search, deeplink). 샌드박스 `/home/user/coupang.py` 로 복사해 씁니다. 키는 `/home/user/.keys/cp_access`, `/home/user/.keys/cp_secret` 파일에서만 읽습니다.
