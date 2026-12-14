#!/usr/bin/env python3
"""쇼핑쇼츠 무료 제작 도구 (54번 형식, 1080x1920).

작업 폴더(예: /home/user/v58) 안의 job.json 을 읽어 씁니다.
  python3 /home/user/shorts/make.py stock <작업폴더> <영문검색어>   # 무료 실사 영상 후보 + 미리보기 sheet.jpg
  python3 /home/user/shorts/make.py ai    <작업폴더>                # 무료 AI: 상품 쓰는 실사 사진 1장 → 5초 영상 1개
  python3 /home/user/shorts/make.py build <작업폴더>                # 장면 만들기 + 자막·음성·구매안내 → shoppingchance_<번호>.mp4
  python3 /home/user/shorts/make.py check <작업폴더>                # 완성 영상 프레임 6장 sheet (check.jpg)

job.json 예시:
{"num":58,"prod_img":"prod.jpg",
 "tops":[["줄1","줄2"],["",""],["",""],["상품명","묶음"]],
 "narr":["훅 문장","손 클로즈업 문장","만족 문장","상품명! 사는 법은 간단해요. 채널 이름 누르고, 링크 들어가서 58번 누르면 쿠팡으로 바로 가요."],
 "ai_photo_prompt":"Show a Korean woman in her 50s using this exact product ...",
 "ai_video_prompt":"Realistic handheld smartphone video ...",
 "stock_id":"24777"}
장면 재료 우선순위 (있는 것부터 씀):
  헤이젠 영상 hg1~hg4.mp4 → 무료 AI 영상 ai.mp4 → 무료 AI 사진 ai.jpg(천천히 확대) → 무료 실사 영상 stock 후보
"""
import json, os, subprocess, sys, glob, re, shutil

HOME = '/home/user'
FONTS = HOME + '/s54/fonts/'
os.environ['HOME'] = HOME
sys.path.insert(0, HOME + '/pylib2')
sys.path.insert(0, HOME + '/pylib')
W, H = 1080, 1920


def sh(cmd, check=True):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit('명령 실패: ' + cmd[:200] + '\n' + r.stderr[-1500:])
    return r


def dur(f):
    return float(subprocess.check_output(
        f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{f}"', shell=True))


def job(d):
    return json.load(open(os.path.join(d, 'job.json')))


# ---------------- 무료 실사 영상 (Mixkit, 상업 사용 무료) ----------------
def stock(d, query):
    os.makedirs(f'{d}/stock', exist_ok=True)
    html = sh(f'curl -sL -A "Mozilla/5.0" "https://mixkit.co/free-stock-video/{query}/"').stdout
    ids = []
    for m in re.findall(r'https://assets\.mixkit\.co/videos/(\d+)/\1-360\.mp4', html):
        if m not in ids:
            ids.append(m)
    ids = ids[:10]
    from PIL import Image, ImageDraw
    thumbs = []
    for i in ids:
        f = f'{d}/stock/{i}.mp4'
        sh(f'curl -s -o {f} https://assets.mixkit.co/videos/{i}/{i}-360.mp4', check=False)
        t = f'{d}/stock/t{i}.jpg'
        if sh(f'ffmpeg -v error -y -ss 2 -i {f} -frames:v 1 -vf scale=-2:200 {t}', check=False).returncode == 0:
            im = Image.open(t).convert('RGB')
            ImageDraw.Draw(im).text((6, 6), i, fill=(255, 255, 0))
            thumbs.append(im)
    if not thumbs:
        print('실사 영상 후보 없음 — 다른 검색어로 다시 해 보세요 (예: washing-dishes, kitchen, cleaning, cold, winter)')
        return
    cols = 5
    rows = (len(thumbs) + cols - 1) // cols
    cw = max(t.width for t in thumbs)
    sheet = Image.new('RGB', (cw * cols, 200 * rows))
    for k, t in enumerate(thumbs):
        sheet.paste(t, ((k % cols) * cw, (k // cols) * 200))
    sheet.save(f'{d}/stock/sheet.jpg')
    json.dump(ids, open(f'{d}/stock/ids.json', 'w'))
    print('후보:', ids, '→', f'{d}/stock/sheet.jpg 를 보고 job.json 의 stock_id(첫 장면)와 stock_ids(대체용)를 정하세요')


def stock_hd(d, i):
    f = f'{d}/stock/h{i}.mp4'
    if os.path.exists(f):
        return f
    for r in ('1080', '720', '360'):
        if sh(f'curl -sf -o {f} https://assets.mixkit.co/videos/{i}/{i}-{r}.mp4', check=False).returncode == 0:
            try:
                dur(f)
                return f
            except Exception:
                pass
    return None


# ---------------- 무료 AI (Hugging Face 공개 데모, 로그인 없이 하루 약 2분) ----------------
def ai(d):
    J = job(d)
    from gradio_client import Client, handle_file
    from PIL import Image
    src = f'{d}/{J.get("prod_img", "prod.jpg")}'
    crop = J.get('ai_crop')  # [x0,y0,x1,y1] 비율, 상품만 남기기 (선택)
    im = Image.open(src).convert('RGB')
    if crop:
        w, h = im.size
        im = im.crop((int(w * crop[0]), int(h * crop[1]), int(w * crop[2]), int(h * crop[3])))
    im.save(f'{d}/ai_src.jpg')
    ok = {'photo': False, 'video': False}
    try:
        c = Client('black-forest-labs/FLUX.1-Kontext-Dev', verbose=False)
        r = c.predict(handle_file(f'{d}/ai_src.jpg'), J['ai_photo_prompt'], 0, True, 2.5, 28, api_name='/infer')
        p = r[0]['path'] if isinstance(r[0], dict) else r[0]
        Image.open(p).convert('RGB').save(f'{d}/ai.jpg', quality=95)
        ok['photo'] = True
        print('무료 AI 사진 완료: ai.jpg')
    except Exception as e:
        print('무료 AI 사진 실패:', str(e)[:300])
        return ok
    try:
        c = Client('zerogpu-aoti/wan2-2-fp8da-aoti-faster', verbose=False)
        neg = ('色调艳丽, 过曝, 静态, 细节模糊不清, 字幕, 文字, 风格, 作品, 画作, 静止, 整体发灰, 最差质量, 低质量, '
               'JPEG压缩残留, 丑陋的, 残缺的, 多余的手指, 画得不好的手部, 画得不好的脸部, 畸形的, 毁容的, 形态畸形的肢体, '
               '手指融合, 静止不动的画面, 杂乱的背景, 背景人很多, 倒着走, text, watermark, logo')
        r = c.predict(handle_file(f'{d}/ai.jpg'), J['ai_video_prompt'], 6, neg, 5, 1, 1, 42, True,
                      api_name='/generate_video')
        p = r[0]['video'] if isinstance(r[0], dict) else r[0]
        shutil.copy(p, f'{d}/ai.mp4')
        ok['video'] = True
        print('무료 AI 영상 완료: ai.mp4', dur(f'{d}/ai.mp4'), '초')
    except Exception as e:
        print('무료 AI 영상 실패 (사진은 있음):', str(e)[:300])
    return ok


# ---------------- 장면 클립 만들기 ----------------
UP = 'unsharp=5:5:0.5,fps=30,setsar=1'
ENC = '-an -c:v libx264 -crf 17 -preset veryfast'


def fit_clip(src, out, need, ss=0.0, crop=None):
    """src 를 9:16 1080x1920 으로, 길이가 모자라면 부드럽게 느리게."""
    D = dur(src) - ss
    slow = max(1.0, need / max(D, 0.1) + 0.02)
    vf = []
    if slow > 1.05:
        vf.append(f'minterpolate=fps=48:mi_mode=mci:mc_mode=aobmc:me_mode=bidir,setpts={slow:.3f}*PTS')
    if crop:
        vf.append(crop)
    vf.append('scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920')
    vf.append(UP)
    sh(f'ffmpeg -v error -y -ss {ss} -i "{src}" -vf "{",".join(vf)}" -t {need:.2f} {ENC} {out}')


def kenburns(img, out, need, zoom_in=True, focus='center'):
    """사진을 천천히 확대/축소 (AI 영상이 막혔을 때)."""
    fr = int(need * 30) + 2
    z = f"'min(1+0.0009*on,1.25)'" if zoom_in else f"'max(1.25-0.0009*on,1)'"
    y = "'ih/2-(ih/zoom/2)'" if focus == 'center' else "'ih-(ih/zoom)'"
    sh(f'ffmpeg -v error -y -loop 1 -i "{img}" -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,'
       f'scale=2160:3840,zoompan=z={z}:x=\'iw/2-(iw/zoom/2)\':y={y}:d={fr}:s=1080x1920:fps=30,{UP}" '
       f'-frames:v {fr} {ENC} {out}')


def product_scene(d, prod, need):
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    bgsrc = f'{d}/ai.jpg' if os.path.exists(f'{d}/ai.jpg') else prod
    bg = Image.open(bgsrc).convert('RGB')
    s = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * s) + 1, int(bg.height * s) + 1)).crop((0, 0, W, H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(28))).enhance(0.7)
    bg.save(f'{d}/bg4.png')
    p = Image.open(prod).convert('RGB')
    p.thumbnail((900, 900), Image.LANCZOS)
    card = Image.new('RGBA', (p.width + 40, p.height + 40), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 40, fill=(255, 255, 255, 255))
    m = Image.new('L', p.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 30, fill=255)
    card.paste(p, (20, 20), m)
    card.save(f'{d}/card.png')
    t = need + 0.2
    cw = min(card.width, 880)
    sh(f'ffmpeg -v error -y -loop 1 -t {t:.2f} -i {d}/bg4.png -loop 1 -t {t:.2f} -i {d}/card.png -filter_complex '
       f'"[1:v]scale=w=\'trunc(({cw}+50*t/{t:.2f})/2)*2\':h=-2:eval=frame[c];[0:v][c]overlay=x=\'(W-w)/2\':y=\'900-h/2\':'
       f'shortest=1,fps=30,format=yuv420p,setsar=1" -t {t:.2f} -c:v libx264 -crf 17 -preset veryfast {d}/v4.mp4')


# ---------------- 글자 그림 (상단 제목, 번호 배지, 자막, 구매 안내) ----------------
def overlays(d, J):
    from PIL import Image, ImageDraw, ImageFont
    BH = lambda s: ImageFont.truetype(FONTS + 'BlackHanSans-Regular.ttf', s)
    NG = lambda s: ImageFont.truetype(FONTS + 'NanumGothic-ExtraBold.ttf', s)

    def ct(dr, y, t, f, fill, sw=0, sf=(0, 0, 0)):
        w = dr.textlength(t, font=f)
        dr.text(((W - w) / 2, y), t, font=f, fill=fill, stroke_width=sw, stroke_fill=sf)

    n = J['num']
    for i, (a, b) in enumerate(J['tops']):
        o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(o)
        for y in range(420):
            dr.line([(0, y), (W, y)], fill=(0, 0, 0, int(150 * (1 - y / 420))))
        dr.rounded_rectangle([36, 40, 330, 108], 28, fill=(255, 214, 0))
        dr.text((62, 52), f'상품번호 {n}번', font=NG(42), fill=(20, 20, 20))
        ct(dr, 140, a, BH(100), (255, 255, 255), 8)
        ct(dr, 260, b, BH(112), (255, 221, 0), 9)
        o.save(f'{d}/top{i}.png')
    # 쿠팡에서 사는 법 3단계 (제품 버튼이라는 말은 쓰지 않음)
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(o)
    dr.rounded_rectangle([70, 860, 1010, 1400], 44, fill=(255, 255, 255, 240), outline=(235, 30, 40), width=10)
    ct(dr, 890, '쿠팡에서 사는 법', BH(84), (235, 30, 40))
    for k, s in enumerate(['채널 이름 누르기', '프로필 링크 누르기', f'{n}번 → 쿠팡 바로 구매']):
        y = 1010 + k * 125
        dr.ellipse([120, y, 210, y + 90], fill=(235, 30, 40))
        t = str(k + 1)
        w = dr.textlength(t, font=BH(64))
        dr.text((165 - w / 2, y + 8), t, font=BH(64), fill=(255, 255, 255))
        dr.text((240, y + 12), s, font=NG(62), fill=(20, 20, 20))
    o.save(f'{d}/cta.png')
    a = Image.new('RGBA', (260, 220), (0, 0, 0, 0))
    ImageDraw.Draw(a).polygon([(40, 0), (220, 0), (220, 90), (260, 90), (130, 220), (0, 90), (40, 90)],
                              fill=(255, 221, 0), outline=(0, 0, 0), width=6)
    a.resize((130, 110)).save(f'{d}/arrow_s.png')
    # 자막
    fs = NG(70)
    meta = []
    for i, t in enumerate(J['narr']):
        ps = [p.strip() for p in re.split(r'(?<=[.?!,])\s+', t) if p.strip()]
        cs = []
        for p in ps:
            if cs and len(cs[-1]) + len(p) <= 14:
                cs[-1] += ' ' + p
            else:
                cs.append(p)
        meta.append(cs)
        for j, c in enumerate(cs):
            o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(o)
            lines = [c]
            if dr.textlength(c, font=fs) > 940 and ' ' in c:
                sp = [m.start() for m in re.finditer(' ', c)]
                k = min(sp, key=lambda s: abs(s - len(c) / 2))
                lines = [c[:k], c[k + 1:]]
            y = 1530 if i < 3 else 1440
            for l in lines:
                w = dr.textlength(l, font=fs)
                dr.text(((W - w) / 2, y), l, font=fs, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
                y += 95
            o.save(f'{d}/sub{i}_{j}.png')
    return meta


def tts(d, J):
    import asyncio, edge_tts

    async def m():
        for i, t in enumerate(J['narr']):
            await edge_tts.Communicate(t, 'ko-KR-SunHiNeural', rate='+12%', pitch='+2Hz').save(f'{d}/a{i}.mp3')
    asyncio.run(m())


def build(d):
    J = job(d)
    n = J['num']
    prod = f'{d}/{J.get("prod_img", "prod.jpg")}'
    meta = overlays(d, J)
    tts(d, J)
    A = [dur(f'{d}/a{i}.mp3') for i in range(4)]
    need = [min(a + 0.25, 8.0) + 0.3 for a in A[:3]] + [A[3] + 0.6]
    used = []
    stock_ids = [J.get('stock_id')] + list(J.get('stock_ids', [])) if J.get('stock_id') else list(J.get('stock_ids', []))
    if not stock_ids and os.path.exists(f'{d}/stock/ids.json'):
        stock_ids = json.load(open(f'{d}/stock/ids.json'))
    stocks = [s for s in (stock_hd(d, i) for i in stock_ids[:3]) if s]

    hg = [f'{d}/hg{k}.mp4' for k in range(1, 5)]
    if all(os.path.exists(f) for f in hg):  # 헤이젠 영상 4개가 있으면 그대로
        for k in range(4):
            fit_clip(hg[k], f'{d}/v{k + 1}.mp4', need[k])
        used = ['헤이젠 영상 4장면']
    else:
        # 1장면: 문제 장면 = 무료 실사 영상 (없으면 AI 사진/영상)
        if stocks:
            fit_clip(stocks[0], f'{d}/v1.mp4', need[0], ss=0.3)
            used.append('1장면 무료 실사 영상')
        elif os.path.exists(f'{d}/ai.mp4'):
            fit_clip(f'{d}/ai.mp4', f'{d}/v1.mp4', need[0])
            used.append('1장면 AI 영상')
        else:
            kenburns(prod, f'{d}/v1.mp4', need[0])
            used.append('1장면 상품 사진')
        # 2·3장면: 상품 쓰는 장면
        if os.path.exists(f'{d}/ai.mp4'):
            D = dur(f'{d}/ai.mp4')
            tmp = f'{d}/ai_half.mp4'
            sh(f'ffmpeg -v error -y -i {d}/ai.mp4 -t {D * 0.55:.2f} -c copy {tmp}')
            fit_clip(tmp, f'{d}/v2.mp4', need[1], crop='crop=iw*0.66:ih*0.705:iw*0.08:ih*0.29')
            fit_clip(f'{d}/ai.mp4', f'{d}/v3.mp4', need[2], ss=D * 0.36)
            used.append('2·3장면 무료 AI 영상(상품 사용)')
        elif os.path.exists(f'{d}/ai.jpg'):
            kenburns(f'{d}/ai.jpg', f'{d}/v2.mp4', need[1], zoom_in=True, focus='bottom')
            kenburns(f'{d}/ai.jpg', f'{d}/v3.mp4', need[2], zoom_in=False)
            used.append('2·3장면 무료 AI 사진(천천히 확대)')
        else:
            for k, v in ((1, 'v2'), (2, 'v3')):
                src = stocks[k] if len(stocks) > k else (stocks[0] if stocks else None)
                if src:
                    fit_clip(src, f'{d}/{v}.mp4', need[k], ss=0.3 if k == 1 else 3.0)
                else:
                    kenburns(prod, f'{d}/{v}.mp4', need[k], zoom_in=(k == 1))
            used.append('2·3장면 무료 실사 영상(AI 막힘)')
    product_scene(d, prod, need[3])
    used.append('4장면 상품 사진 + 구매 안내')

    parts = []
    for i, cs in enumerate(meta):
        a = A[i]
        D = a + 0.25 if i == 3 else min(a + 0.25, 8.0)
        tot = sum(len(c) for c in cs)
        t = 0.0
        inp = f'-i {d}/v{i + 1}.mp4 -i {d}/top{i}.png '
        base = '[0:v]scale=1080:1920,setsar=1,fps=30'
        if i == 0:
            base += ",zoompan=z='1.08-0.08*min(on/18,1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30"
        flt = base + '[b];[b][1:v]overlay[v0];'
        last = 'v0'
        k = 2
        for j, c in enumerate(cs):
            inp += f'-i {d}/sub{i}_{j}.png '
            dd = a * len(c) / tot
            e = D if j == len(cs) - 1 else t + dd
            flt += f"[{last}][{k}:v]overlay=enable='between(t,{t:.2f},{e:.2f})'[v{k}];"
            last = f'v{k}'
            k += 1
            t += dd
        if i == 3:
            inp += f'-i {d}/cta.png -loop 1 -i {d}/arrow_s.png '
            flt += (f"[{last}][{k}:v]overlay=enable='gte(t,3.0)'[c1];[c1][{k + 1}:v]overlay=x=70:y='1690+20*sin(t*9)':"
                    f"enable='gte(t,3.0)':shortest=1[c2];")
            last = 'c2'
            k += 2
        sh(f'ffmpeg -y {inp} -i {d}/a{i}.mp3 -filter_complex "{flt}[{k}:a]apad=whole_dur={D:.2f}[aa]" -map [{last}] '
           f'-map [aa] -t {D:.2f} -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r 30 -c:a aac -ar 44100 '
           f'-b:a 160k {d}/p{i}.mp4')
        parts.append(f"file '{d}/p{i}.mp4'")
    open(f'{d}/list.txt', 'w').write('\n'.join(parts))
    out = f'{d}/shoppingchance_{n}.mp4'
    sh(f'ffmpeg -y -f concat -safe 0 -i {d}/list.txt -c:v copy -af loudnorm=I=-14:TP=-1.5 -c:a aac -b:a 160k {out}')
    json.dump(used, open(f'{d}/used.json', 'w'), ensure_ascii=False)
    print('완성:', out, f'{dur(out):.1f}초', '/', ', '.join(used))


def check(d):
    from PIL import Image
    J = job(d)
    out = f'{d}/shoppingchance_{J["num"]}.mp4'
    T = dur(out)
    ims = []
    for k in range(6):
        t = T * (k + 0.5) / 6
        f = f'{d}/chk{k}.jpg'
        sh(f'ffmpeg -v error -y -ss {t:.2f} -i {out} -frames:v 1 -vf scale=200:-2 {f}')
        ims.append(Image.open(f))
    o = Image.new('RGB', (200 * 6, ims[0].height))
    for k, im in enumerate(ims):
        o.paste(im, (200 * k, 0))
    o.save(f'{d}/check.jpg', quality=80)
    print('check.jpg 저장 — image_paths 로 눈으로 확인하세요')


if __name__ == '__main__':
    cmd, d = sys.argv[1], sys.argv[2].rstrip('/')
    if cmd == 'stock':
        stock(d, sys.argv[3])
    elif cmd == 'ai':
        print(json.dumps(ai(d), ensure_ascii=False))
    elif cmd == 'build':
        build(d)
    elif cmd == 'check':
        check(d)
