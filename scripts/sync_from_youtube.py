#!/usr/bin/env python3
"""유튜브 채널 공개 피드에서 새 쇼핑쇼츠 번호를 찾아 products.json 에 추가합니다.
설명란 형식: 'N번 = 영상 속 상품명' 줄과 '쿠팡 바로가기: https://link.coupang.com/a/…' 줄.
기존 항목은 바꾸지 않고, 없는 번호만 추가합니다."""
import json, re, sys, time, html, urllib.request
from datetime import datetime, timezone, timedelta

CHANNEL = "UC4Cho1nf3SXBn5ZOH7YysKw"  # 지혜로운 1분꿀템
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}"
LINK_RE = re.compile(r"https://link\.coupang\.com/a/[A-Za-z0-9]+")
KST = timezone(timedelta(hours=9))

def load_feed(src):
    if src:
        return open(src, encoding="utf-8").read()
    # 유튜브가 가끔 503을 주므로 두 주소를 번갈아 여러 번 다시 시도한다
    urls = [FEED, "https://www.youtube.com/feeds/videos.xml?playlist_id=UU" + CHANNEL[2:]]
    last = None
    for attempt in range(8):
        url = urls[attempt % 2]
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
            if "<entry>" in xml:
                return xml
            last = "빈 피드"
        except Exception as e:
            last = e
        time.sleep(15 * (attempt + 1))
    # 유튜브가 계속 막으면 실패 메일 대신 경고만 남기고 다음 예약 실행에 맡긴다
    print(f"::warning::유튜브 피드를 못 읽음, 다음 실행에서 다시 시도: {last}")
    return None

def parse(xml):
    out = []
    for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S):
        g = lambda p: (re.search(p, e, re.S) or [None, ""])[1]
        title = html.unescape(g(r"<title>(.*?)</title>"))
        desc = html.unescape(g(r"<media:description>(.*?)</media:description>"))
        m = re.search(r"\((\d+)번\)", title) or re.search(r"^(\d+)번\s*=", desc, re.M)
        link = LINK_RE.search(desc)
        if not m or not link:
            continue
        num = int(m.group(1))
        nm = re.search(rf"^{num}번\s*=\s*(?:영상 속\s*)?(.+)$", desc, re.M)
        name = (nm.group(1).strip() if nm else re.sub(r"\s*\(\d+번\)\s*$", "", title)).strip()
        pub = g(r"<published>(.*?)</published>")
        try:
            dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
        except ValueError:
            dt = datetime.now(timezone.utc)
        out.append({"num": num, "name": name, "link": link.group(0),
                    "date": dt.astimezone(KST).strftime("%Y-%m-%d"),
                    "upd": int(dt.timestamp() * 1000),
                    "vid": g(r"<yt:videoId>(.*?)</yt:videoId>"),
                    "img": g(r'<media:thumbnail url="(.*?)"')})
    return out

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "products.json"
    feed = sys.argv[2] if len(sys.argv) > 2 else None
    data = json.load(open(path, encoding="utf-8"))
    have = {i["num"] for i in data["items"]}
    xml = load_feed(feed)
    if xml is None:
        return
    new = [i for i in parse(xml) if i["num"] not in have]
    if not new:
        print("새 상품 없음"); return
    for i in sorted(new, key=lambda x: x["num"]):
        data["items"].append(i); print("추가:", i["num"], i["name"])
    data["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    s = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    json.loads(s)
    open(path, "w", encoding="utf-8").write(s)

if __name__ == "__main__":
    main()
