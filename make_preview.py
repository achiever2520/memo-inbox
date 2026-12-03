"""미리보기 이미지 생성: 폰(390×844)·노트북(1280×800) 화면을 한 장으로 합친다.
실행:  python3 projects/memo-inbox/make_preview.py
결과:  downloads/memo_inbox_preview.png
"""
import http.server
import json
import os
import socketserver
import threading
import time

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads/memo_inbox_preview.png"
SHOTS = "/workspace/browser"
PORT = 8769

now = time.time()
MIN = 60_000  # 1분(ms)

def item(i, text, tags, mins_ago, done=False, pinned=False):
    t = int(now * 1000 - mins_ago * MIN)
    return {"id": f"demo{i}", "text": text, "tags": tags, "created": t, "upd": t,
            "done": done, "pinned": pinned}

SEED = {
    "v": 1, "updatedAt": int(now * 1000), "deleted": {},
    "items": [
        item(1, "릴스 후킹 첫 문장, 결론부터 던지는 버전으로 3개 다시 써보기", ["콘텐츠소재", "할일"], 12),
        item(2, "잘 되는 계정은 결국 본질을 같은 말로 반복한다는 걸 느꼈다", ["깨달음"], 48),
        item(3, "훅팟 B2B 가격 구조 — 무료로 보이게 하되 실행하면 유지되는 모델 다시 계산", ["사업·B2B"], 95),
        item(4, "메모 앱에 '던지면 자동 분류' 붙이면 카톡 나에게 보내기 습관이 그대로 넘어오겠다", ["아이디어"], 150, pinned=True),
        item(5, "미스터카츠 이중결제 환불 전화 문의", ["할일", "쇼핑·생활"], 260, done=True),
        item(6, "내일 카페에서 원고 마무리하고 저녁에 편집", ["할일"], 26 * 60),
        item(7, "33부동산 숏폼 두 번째 대본 — 첫 3초에 숫자 넣기", ["콘텐츠소재"], 27 * 60),
        item(8, "요즘은 일이 재밌다. 이 감각을 오래 가져가고 싶다", ["감정·일기"], 28 * 60),
    ],
}


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def shoot(pw, w, h, name, full=False):
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                        locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script("localStorage.setItem('memo_inbox_v1', %s);" % json.dumps(json.dumps(SEED)))
    page = ctx.new_page()
    page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    page.wait_for_timeout(700)
    page.evaluate("window.scrollTo(0,0)")
    path = os.path.join(SHOTS, name)
    page.screenshot(path=path, full_page=full)
    b.close()
    return path


def rounded(img, r=28):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0] - 1, img.size[1] - 1], radius=r, fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def main():
    os.makedirs(SHOTS, exist_ok=True)
    httpd = serve()
    try:
        with sync_playwright() as pw:
            m = shoot(pw, 390, 844, "preview_mobile.png")
            d = shoot(pw, 1280, 800, "preview_desktop.png")
    finally:
        httpd.shutdown()

    mob = Image.open(m).convert("RGB")
    desk = Image.open(d).convert("RGB")

    # 크기 맞추기
    mob_h = 1240
    mob = mob.resize((round(mob.width * mob_h / mob.height), mob_h), Image.LANCZOS)
    desk_w = 1500
    desk = desk.resize((desk_w, round(desk.height * desk_w / desk.width)), Image.LANCZOS)

    pad, gap, top = 56, 44, 96
    W = pad * 2 + mob.width + gap + desk.width
    H = top + max(mob.height, desk.height) + 64
    canvas = Image.new("RGB", (W, H), (244, 246, 249))
    dr = ImageDraw.Draw(canvas)

    def label(text, x, y):
        dr.rounded_rectangle([x, y, x + dr.textlength(text) + 30, y + 34], radius=17, fill=(226, 232, 240))
        dr.text((x + 15, y + 9), text, fill=(71, 85, 105))

    label("폰 · 390 × 844", pad, 38)
    label("노트북 · 1280 × 800", pad + mob.width + gap, 38)

    y0 = top
    y_desk = top + max(0, (mob.height - desk.height) // 2)
    canvas.paste(rounded(mob, 26), (pad, y0), rounded(mob, 26))
    canvas.paste(rounded(desk, 20), (pad + mob.width + gap, y_desk), rounded(desk, 20))

    canvas.save(OUT, optimize=True)
    print("wrote", OUT, canvas.size)


if __name__ == "__main__":
    main()
