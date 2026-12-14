#!/usr/bin/env python3
"""샌드박스 준비: 없을 때만 설치 (pip 없이 PyPI 휠을 직접 풀어 씀).
  python3 /home/user/shorts/setup.py
"""
import json, os, subprocess, urllib.request, zipfile, io, sys

HOME = '/home/user'
PKGS = {
    HOME + '/pylib': ['edge-tts', 'aiohttp', 'aiohappyeyeballs', 'aiosignal', 'attrs', 'frozenlist', 'multidict',
                      'propcache', 'yarl', 'idna', 'certifi', 'tabulate', 'typing_extensions'],
    HOME + '/pylib2': ['gradio_client', 'websockets'],
}
TEST = {HOME + '/pylib': 'edge_tts', HOME + '/pylib2': 'gradio_client'}
FONTS = {
    'BlackHanSans-Regular.ttf': 'https://github.com/google/fonts/raw/main/ofl/blackhansans/BlackHanSans-Regular.ttf',
    'NanumGothic-ExtraBold.ttf': 'https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-ExtraBold.ttf',
}
PY = f'cp{sys.version_info.major}{sys.version_info.minor}'


def wheel_url(name):
    d = json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{name}/json', timeout=30))
    urls = d['urls']
    for u in urls:
        f = u['filename']
        if f.endswith('.whl') and 'py3-none-any' in f:
            return u['url']
    for u in urls:
        f = u['filename']
        if f.endswith('.whl') and PY in f and 'manylinux' in f and 'x86_64' in f:
            return u['url']
    for u in urls:
        f = u['filename']
        if f.endswith('.whl') and 'abi3' in f and 'manylinux' in f and 'x86_64' in f:
            return u['url']
    raise RuntimeError('맞는 휠 없음: ' + name)


for target, names in PKGS.items():
    ok = subprocess.run([sys.executable, '-c', f'import sys;sys.path.insert(0,"{target}");import {TEST[target]}'],
                        capture_output=True).returncode == 0
    if ok:
        print('있음:', target)
        continue
    os.makedirs(target, exist_ok=True)
    for n in names:
        u = wheel_url(n)
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())).extractall(target)
        print('설치:', n)

fd = HOME + '/s54/fonts/'
os.makedirs(fd, exist_ok=True)
for f, u in FONTS.items():
    if not os.path.exists(fd + f):
        subprocess.run(['curl', '-sfL', '-o', fd + f, u], check=True)
        print('글꼴:', f)
print('준비 완료')
