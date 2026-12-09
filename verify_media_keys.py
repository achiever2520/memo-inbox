"""메모 인박스 — 사이드바 여백 · 사진 붙여넣기 · 키보드 단축키 검증.

1) 여백: 1440×900 · 1280×800 · 390×844 에서 입력창→힌트→꼬리표→통계 사이 간격이
   충분하고(겹침 0), 시점 탭 바가 사이드바 밖 메모 목록 바로 위에 있는지, 가로 넘침이 없는지.
   데스크톱 메모칸은 150px 이상에 세로 크기 조절(resize:vertical), 모바일은 기존 콤팩트.
2) 사진: 붙여넣기(Ctrl+V) · 파일 선택 · 드래그앤드롭 · 사진만 저장 · 새로고침 유지 ·
   확대 보기 · 고치기 시트에서 추가/삭제 · MAX 4장 · 용량 예산.
3) 단축키: ⌥/Ctrl+1~4·0(입력창 안에서 글자 안 찍힘) · ⌘/Ctrl+Enter 저장 · ⌥P 고정 ·
   입력칸 밖 숫자 1~4 · Esc 두 번 닫기 · 단축키 바꾸기/새로고침 유지/기본값 복원.

실행:
  LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \\
    python3 projects/memo-inbox/verify_media_keys.py

  # 라이브(배포본)에 대해서도
  MEMO_BASE="https://achiever2520.github.io/memo-inbox/" python3 projects/memo-inbox/verify_media_keys.py
"""
import base64
import http.server
import json
import os
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8794
SHOTS = "/workspace/browser/media_keys"
OUT = "/workspace/downloads"
TMP = "/workspace/browser/media_keys/src"
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

BASE = os.environ.get("MEMO_BASE", "").strip()
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


URL = BASE or f"http://127.0.0.1:{PORT}/index.html"

LEGACY = [
    ("예전 메모 — 사진 기능 전에 쓴 글", ["깨달음"]),
    ("예전 할일 — 환불 문의 전화하기", ["할일"]),
]


def legacy_state():
    now = int(time.time() * 1000)
    items = []
    for i, (text, tags) in enumerate(LEGACY):
        items.append({"id": f"old{i+1}", "text": text, "tags": tags,
                      "created": now - (i + 1) * 3600 * 1000, "upd": now - (i + 1) * 3600 * 1000,
                      "done": False, "pinned": False})
    return {"v": 1, "updatedAt": now - 7200 * 1000, "items": items, "deleted": {}}


def make_images():
    from PIL import Image, ImageDraw
    paths = []
    for name, size, color in [("wide.png", (1600, 1000), (49, 130, 246)),
                              ("tall.png", (900, 1400), (240, 68, 82)),
                              ("third.png", (1200, 800), (16, 185, 129)),
                              ("fourth.png", (800, 800), (250, 204, 21)),
                              ("fifth.png", (640, 480), (139, 92, 246))]:
        im = Image.new("RGB", size, (255, 255, 255))
        d = ImageDraw.Draw(im)
        for y in range(size[1]):
            t = y / max(1, size[1] - 1)
            d.line([(0, y), (size[0], y)], fill=(int(color[0] * (1 - t) + 255 * t),
                                                 int(color[1] * (1 - t) + 255 * t),
                                                 int(color[2] * (1 - t) + 255 * t)))
        d.rectangle([size[0] // 10, size[1] // 3, size[0] * 9 // 10, size[1] * 2 // 3],
                    outline=(20, 20, 20), width=8)
        d.text((size[0] // 10 + 30, size[1] // 3 + 30), f"MEMO INBOX {name}", fill=(20, 20, 20))
        p = os.path.join(TMP, name)
        im.save(p)
        paths.append(p)
    return paths


def mac_ctx(browser, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    ctx.add_init_script("Object.defineProperty(navigator,'platform',{get:()=> 'MacIntel'})")
    return ctx


def seed(page, state):
    """한 번만 심는다 — add_init_script 는 새로고침마다 다시 심겨서 저장 유지 검증을 방해한다."""
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.evaluate("s => localStorage.setItem('memo_inbox_v1', s)", json.dumps(state))
    page.reload(wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(700)


def gaps(page):
    return page.evaluate("""() => {
      const g = s => { const e = document.querySelector(s); if (!e) return null;
        const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        if (cs.display === 'none' || (!r.width && !r.height)) return null;
        return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, h: r.height, w: r.width}; };
      const c = g('#composerForm'), hint = g('#hint'), hf = g('#hfilter'), f = g('#filters'), st = g('#stats');
      const feed = g('#feed'), side = g('.side');
      const ta = document.querySelector('.composer textarea'); const tcs = getComputedStyle(ta);
      return {composer: c, hint: hint, hfilter: hf, filters: f, stats: st, feed: feed, side: side,
              ta: {h: ta.offsetHeight, min: tcs.minHeight, max: tcs.maxHeight, resize: tcs.resize, vh: innerHeight},
              sw: document.documentElement.scrollWidth, iw: window.innerWidth};
    }""")


def check_spacing(page, label, need_stats):
    """사이드바에는 꼬리표·통계만, 시점 탭 바는 메모 목록 맨 위에 따로 있는지."""
    g = gaps(page)
    c, hint, hf, f, st, feed, side = g["composer"], g["hint"], g["hfilter"], g["filters"], g["stats"], g["feed"], g["side"]
    check(f"{label}: 가로 넘침 없음", g["sw"] <= g["iw"] + 1, f'{g["sw"]}/{g["iw"]}')
    if not (c and hint and f and hf and feed and side):
        check(f"{label}: 블록 측정", False, g)
        return
    d1, d3 = hint["top"] - c["bottom"], f["top"] - hint["bottom"]
    check(f"{label}: 입력창→힌트 간격 ≥12", d1 >= 11.5, round(d1, 1))
    check(f"{label}: 힌트→꼬리표 간격 ≥12", d3 >= 11.5, round(d3, 1))
    if need_stats and st:
        d4 = st["top"] - f["bottom"]
        check(f"{label}: 꼬리표→통계 간격 ≥16", d4 >= 15.5, round(d4, 1))
    # 시점 탭 바는 사이드바가 아니라 메모 목록 바로 위에
    check(f"{label}: 시점 탭 바가 사이드바 밖", hf["left"] >= side["right"] - 1 or hf["top"] >= side["bottom"] - 1,
          f'hf=({hf["left"]:.0f},{hf["top"]:.0f}) side=({side["left"]:.0f}-{side["right"]:.0f},{side["top"]:.0f}-{side["bottom"]:.0f})')
    check(f"{label}: 시점 탭 바가 목록 바로 위", 0 <= feed["top"] - hf["bottom"] <= 22,
          round(feed["top"] - hf["bottom"], 1))
    # 겹침 없음 (사이드바 블록끼리, 그리고 시점 탭 바는 목록 위에만)
    overlap = (hint["top"] < c["bottom"] - 0.5) or (f["top"] < hint["bottom"] - 0.5) or (feed["top"] < hf["bottom"] - 0.5)
    check(f"{label}: 블록 겹침 0", not overlap, "")
    # 입력칸: 데스크톱은 넉넉하게 + 직접 크기 조절, 모바일은 기존처럼 콤팩트
    ta = g["ta"]
    if g["iw"] >= 720:
        check(f"{label}: 입력칸 높이 150px 이상", ta["h"] >= 150, ta["h"])
        check(f"{label}: 입력칸 max-height 45vh", ta["max"].endswith("px") and abs(float(ta["max"][:-2]) - 0.45 * ta["vh"]) < 2, ta["max"])
        check(f"{label}: 입력칸 세로 크기 조절 가능(resize:vertical)", ta["resize"] == "vertical", ta["resize"])
    else:
        check(f"{label}: 모바일 입력칸은 기존 콤팩트(120px 이하)", ta["h"] <= 120, ta["h"])
        check(f"{label}: 모바일은 크기 조절 손잡이 없음", ta["resize"] == "none", ta["resize"])


def run():
    imgs = make_images()
    errs = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ───────────── 1. 여백: 데스크톱 1440 · 맥북 1280 ─────────────
        for w, h in [(1440, 900), (1280, 800)]:
            ctx = mac_ctx(browser, w, h)
            page = ctx.new_page()
            page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
            seed(page, legacy_state())
            check_spacing(page, f"{w}×{h}", True)
            # 칩 줄끼리도 붙지 않는지 (꼬리표 칩 행 간격)
            rowgap = page.evaluate("""() => {
              const chips = [...document.querySelectorAll('#filters .chip')];
              const rows = [];
              chips.forEach(c => { const r = c.getBoundingClientRect();
                const row = rows.find(x => Math.abs(x.top - r.top) < 3);
                if (row) row.bottom = Math.max(row.bottom, r.bottom); else rows.push({top: r.top, bottom: r.bottom}); });
              let minGap = 999;
              for (let i = 1; i < rows.length; i++) minGap = Math.min(minGap, rows[i].top - rows[i-1].bottom);
              return {rows: rows.length, minGap};
            }""")
            check(f"{w}×{h}: 꼬리표 칩 줄 간격 ≥6", rowgap["minGap"] >= 5.5, rowgap)
            page.screenshot(path=os.path.join(SHOTS, f"spacing_{w}.png"))
            ctx.close()

        # ───────────── 2. 사진 · 단축키 (데스크톱 1440) ─────────────
        ctx = mac_ctx(browser, 1440, 900)
        page = ctx.new_page()
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        seed(page, legacy_state())

        check("예전 메모 2개 보존", page.locator(".item").count() == 2, page.locator(".item").count())

        # 단축키 힌트가 칩에 보이는지 (맥 표기 ⌥)
        tips = page.evaluate("""() => [...document.querySelectorAll('#hpick .keytip')].map(e => e.textContent)""")
        check("시점 칩에 단축키 힌트(⌥1~4)", len(tips) == 4 and all("⌥" in t for t in tips), tips)
        check("저장 버튼에 ⌘↵ 힌트", "⌘" in page.inner_text("#editSave") or "⌘" in page.evaluate(
            "document.querySelector('#editSave .keytip').textContent"),
            page.evaluate("document.querySelector('#editSave .keytip').textContent"))

        # ── 붙여넣기 ──
        b64 = base64.b64encode(open(imgs[0], "rb").read()).decode()
        page.click("#input")
        page.evaluate("""async (b64) => {
          const bin = atob(b64); const buf = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
          const file = new File([buf], 'shot.png', {type:'image/png'});
          const dt = new DataTransfer(); dt.items.add(file);
          const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
          document.getElementById('input').dispatchEvent(ev);
        }""", b64)
        page.wait_for_selector("#draftImgs .dthumb", timeout=8000)
        check("붙여넣기 → 입력창 썸네일", page.locator("#draftImgs .dthumb").count() == 1,
              page.locator("#draftImgs .dthumb").count())
        check("붙여넣기 후 글자 안 찍힘", page.input_value("#input") == "", repr(page.input_value("#input")))
        page.screenshot(path=os.path.join(SHOTS, "paste_draft.png"))

        # 붙인 사진 저장 (텍스트 없이)
        page.keyboard.press("Enter")
        page.wait_for_timeout(700)
        check("사진만 붙여도 저장", page.locator(".item").count() == 3, page.locator(".item").count())
        first = page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('memo_inbox_v1'));
            const it = s.items.find(i => (i.images||[]).length); return it ? {text: it.text, n: it.images.length,
            head: it.images[0].slice(0, 22), len: it.images[0].length} : null; }""")
        check("저장된 메모에 images 1장", first and first["n"] == 1, first)
        check("사진이 data:image/ (압축 저장)", first and first["head"].startswith("data:image/"), first and first["head"])
        check("사진 용량 예산(≤150k자)", first and first["len"] <= 150000, first and first["len"])
        check("사진 카드에 썸네일 표시", page.locator(".item .thumb").count() == 1, page.locator(".item .thumb").count())

        # ── 새로고침 유지 ──
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(800)
        check("새로고침 후 사진 유지", page.locator(".item .thumb").count() == 1, page.locator(".item .thumb").count())
        check("새로고침 후 예전 메모 유지", page.locator(".item").count() == 3, page.locator(".item").count())

        # ── 확대 보기 ──
        page.click(".item .thumb")
        page.wait_for_timeout(400)
        check("사진 클릭 → 확대 보기", page.locator("#lightbox.open").count() == 1)
        check("확대 보기 카운터", page.inner_text("#lbCount").strip() == "1 / 1", page.inner_text("#lbCount"))
        page.screenshot(path=os.path.join(OUT, "memo_img_lightbox.png"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        check("Esc 로 확대 보기 닫힘", page.locator("#lightbox.open").count() == 0)

        # ── 고치기 시트에서 사진 추가 ──
        page.click(".item .body")
        page.wait_for_timeout(500)
        check("고치기 시트 열림", page.locator("#editSheet.open").count() == 1)
        check("고치기 시트에 사진 1장", page.locator("#editImgs .ethumb").count() == 1,
              page.locator("#editImgs .ethumb").count())
        with page.expect_file_chooser() as fc:
            page.click("#editImgAdd")
        fc.value.set_files(imgs[1])
        page.wait_for_timeout(1800)
        check("고치기에서 사진 추가 → 2장", page.locator("#editImgs .ethumb").count() == 2,
              page.locator("#editImgs .ethumb").count())
        # 고치기 본문에 붙여넣기(Cmd+V)도 그 메모로 들어가는지
        b64b = base64.b64encode(open(imgs[2], "rb").read()).decode()
        page.click("#editText")
        page.evaluate("""async (b64) => {
          const bin = atob(b64); const buf = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
          const file = new File([buf], 'paste2.png', {type:'image/png'});
          const dt = new DataTransfer(); dt.items.add(file);
          document.getElementById('editText').dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles:true, cancelable:true}));
        }""", b64b)
        page.wait_for_timeout(1800)
        check("고치기에서 붙여넣기 → 3장", page.locator("#editImgs .ethumb").count() == 3,
              page.locator("#editImgs .ethumb").count())
        page.click("#editImgs .ethumb .rm")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(SHOTS, "edit_media.png"))
        # ⌘+Enter 로 저장
        page.keyboard.press("Meta+Enter")
        page.wait_for_timeout(600)
        check("⌘+Enter 로 저장(시트 닫힘)", page.locator("#editSheet.open").count() == 0)
        check("카드에 사진 2장", page.locator(".item .thumb").count() == 2, page.locator(".item .thumb").count())

        # ── 여러 장 확대 보기 + 다음 사진 ──
        page.click(".item .thumb")
        page.wait_for_timeout(300)
        check("2장 확대 보기 카운터", page.inner_text("#lbCount").strip() == "1 / 2", page.inner_text("#lbCount"))
        page.click("#lbNext")
        page.wait_for_timeout(200)
        check("다음 사진 보기", page.inner_text("#lbCount").strip() == "2 / 2", page.inner_text("#lbCount"))
        page.click("#lbClose")
        page.wait_for_timeout(250)

        # ── 사진 빼기 ──
        page.click(".item .body")
        page.wait_for_timeout(400)
        page.click("#editImgs .ethumb .rm")
        page.wait_for_timeout(200)
        check("고치기에서 사진 빼기 → 1장", page.locator("#editImgs .ethumb").count() == 1,
              page.locator("#editImgs .ethumb").count())
        page.keyboard.press("Control+Enter")
        page.wait_for_timeout(600)
        check("Ctrl+Enter 로 저장", page.locator("#editSheet.open").count() == 0)
        check("카드 사진 1장으로", page.locator(".item .thumb").count() == 1, page.locator(".item .thumb").count())

        # ── 드래그앤드롭 ──
        page.evaluate("""async (b64) => {
          const bin = atob(b64); const buf = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
          const file = new File([buf], 'drop.png', {type:'image/png'});
          const dt = new DataTransfer(); dt.items.add(file);
          const form = document.getElementById('composerForm');
          form.dispatchEvent(new DragEvent('dragover', {dataTransfer: dt, bubbles:true, cancelable:true}));
          form.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles:true, cancelable:true}));
        }""", b64)
        page.wait_for_selector("#draftImgs .dthumb", timeout=8000)
        check("드래그앤드롭으로 사진 담김", page.locator("#draftImgs .dthumb").count() == 1,
              page.locator("#draftImgs .dthumb").count())
        # 4장 제한 (첨부 버튼 = 입력창으로 설정)
        with page.expect_file_chooser() as fc:
            page.click("#attachBtn")
        fc.value.set_files(imgs[:5])
        page.wait_for_timeout(2500)
        check("사진은 한 메모에 4장까지", page.locator("#draftImgs .dthumb").count() == 4,
              page.locator("#draftImgs .dthumb").count())
        page.fill("#input", "사진 네 장 붙인 메모")
        page.press("#input", "Enter")
        page.wait_for_timeout(800)
        check("사진 4장 + 글 저장", page.evaluate(
            "JSON.parse(localStorage.getItem('memo_inbox_v1')).items.filter(i => (i.images||[]).length === 4).length") == 1)
        # 맥북 폭(1280×800)에서 사진까지 보이는 데스크톱 스크린샷
        page.set_viewport_size({"width": 1280, "height": 800})
        page.wait_for_timeout(500)
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=os.path.join(OUT, "memo_img_desktop.png"))
        page.set_viewport_size({"width": 1440, "height": 900})
        page.wait_for_timeout(400)

        # ── 시점 단축키: 입력창 안에서 글자 안 찍힘 ──
        page.fill("#input", "단축키 테스트")
        page.press("#input", "Alt+Digit1")
        page.wait_for_timeout(200)
        v = page.input_value("#input")
        check("⌥1: 글자 그대로(¡ 없음)", v == "단축키 테스트", repr(v))
        check("⌥1: 내일 선택", page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed") == "true",
              page.evaluate("document.querySelector('#hpick .hbtn[data-h=\\'tomorrow\\']').getAttribute('aria-pressed')"))
        page.press("#input", "Alt+Digit2")
        page.wait_for_timeout(150)
        check("⌥2: 일주일로 이동", page.get_attribute('#hpick .hbtn[data-h="week"]', "aria-pressed") == "true")
        check("⌥2: 내일 해제", page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed") == "false")
        page.press("#input", "Alt+Digit4")
        page.wait_for_timeout(150)
        check("⌥4: 5년 뒤", page.get_attribute('#hpick .hbtn[data-h="five_years"]', "aria-pressed") == "true")
        page.press("#input", "Alt+Digit0")
        page.wait_for_timeout(150)
        check("⌥0: 시점 해제", page.evaluate(
            "[...document.querySelectorAll('#hpick .hbtn')].every(b => b.getAttribute('aria-pressed') === 'false')"))
        page.press("#input", "Control+Digit3")
        page.wait_for_timeout(150)
        check("Ctrl+3: 한 달(병행 지원)", page.get_attribute('#hpick .hbtn[data-h="month"]', "aria-pressed") == "true")
        check("⌥/Ctrl 단축키 후 글자 그대로", page.input_value("#input") == "단축키 테스트", repr(page.input_value("#input")))
        page.screenshot(path=os.path.join(SHOTS, "shortcut_horizon.png"))
        page.press("#input", "Alt+Digit0")
        page.wait_for_timeout(120)
        page.fill("#input", "")

        # ── 입력칸 밖 숫자 1~4 ──
        page.evaluate("document.activeElement && document.activeElement.blur()")
        page.keyboard.press("2")
        page.wait_for_timeout(200)
        check("입력칸 밖 숫자 2 → 일주일", page.get_attribute('#hpick .hbtn[data-h="week"]', "aria-pressed") == "true")
        page.keyboard.press("0")
        page.wait_for_timeout(150)
        check("입력칸 밖 숫자 0 → 해제", page.evaluate(
            "[...document.querySelectorAll('#hpick .hbtn')].every(b => b.getAttribute('aria-pressed') === 'false')"))

        # ── 모달: 시점 · 고정 · 저장 · Esc (예전 메모 old1) ──
        page.click('[data-id="old1"] .body')
        page.wait_for_timeout(450)
        page.click("#editText")
        page.keyboard.press("Alt+Digit2")
        page.wait_for_timeout(200)
        check("모달 ⌥2: 일주일 선택", "on" in (page.get_attribute('#editHorizon .tagbtn[data-h="week"]', "class") or ""),
              page.get_attribute('#editHorizon .tagbtn[data-h="week"]', "class"))
        check("모달 ⌥2: 본문 글자 그대로", page.input_value("#editText") == "예전 메모 — 사진 기능 전에 쓴 글",
              repr(page.input_value("#editText")))
        page.keyboard.press("Alt+KeyP")
        page.wait_for_timeout(250)
        check("⌥P: 고정 토글", "고정 해제" in page.inner_text("#pinBtn"), page.inner_text("#pinBtn"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        check("Esc 한 번: 모달 유지 + 커서만 빠짐", page.locator("#editSheet.open").count() == 1 and
              page.evaluate("document.activeElement.id !== 'editText'"))
        page.keyboard.press("Control+Enter")
        page.wait_for_timeout(600)
        check("Ctrl+Enter: 저장되어 닫힘", page.locator("#editSheet.open").count() == 0)
        pinned = page.evaluate("""() => {
          const s = JSON.parse(localStorage.getItem('memo_inbox_v1'));
          const it = s.items.find(i => i.id === 'old1');
          return {pinned: !!it.pinned, horizon: it.horizon || null};
        }""")
        check("⌥P·⌥2 결과가 저장됨", pinned["pinned"] and pinned["horizon"] == "week", pinned)
        page.wait_for_timeout(200)

        # ── 단축키 안내·바꾸기 ──
        page.click("#keysBtn")
        page.wait_for_timeout(450)
        check("단축키 팝업 열림", page.locator("#keysSheet.open").count() == 1)
        rows = page.evaluate("""() => [...document.querySelectorAll('#keysRows .keysrow')].map(r => ({
            k: r.dataset.k, name: r.querySelector('b').textContent, badge: r.querySelector('.keybadge').textContent,
            btn: r.querySelector('.minibtn').textContent }))""")
        check("단축키 항목 7개", len(rows) == 7 and [r["k"] for r in rows] ==
              ["h1", "h2", "h3", "h4", "h0", "pin", "save"], [r["name"] for r in rows])
        check("기본 단축키 표시(⌥1 · ⌘↵)", rows[0]["badge"] == "⌥1" and rows[6]["badge"] == "⌘↵",
              (rows[0]["badge"], rows[6]["badge"]))
        page.screenshot(path=os.path.join(OUT, "memo_shortcuts_modal.png"))

        # 내일 → ⌥N 으로 바꾸기
        page.click('#keysRows .keysrow[data-k="h1"] .minibtn')
        page.wait_for_timeout(250)
        check("변경 대기 상태", "키를 누르세요" in page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge'),
              page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge'))
        page.keyboard.press("Alt+KeyN")
        page.wait_for_timeout(350)
        check("새 단축키로 저장(⌥N)", page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge').strip() == "⌥N",
              page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge'))
        stored = page.evaluate("localStorage.getItem('memo_inbox_shortcuts_v1')")
        check("별도 키에 저장(memo_inbox_shortcuts_v1)", stored and json.loads(stored)["h1"]["code"] == "KeyN", stored)
        check("메모 데이터 키는 그대로(memo_inbox_v1)",
              page.evaluate("!!localStorage.getItem('memo_inbox_v1')"))
        check("시점 칩 힌트도 ⌥N 로 갱신",
              page.evaluate("document.querySelector('#hpick .hbtn[data-h=\\'tomorrow\\'] .keytip').textContent") == "⌥N",
              page.evaluate("document.querySelector('#hpick .hbtn[data-h=\\'tomorrow\\'] .keytip').textContent"))

        # 수식 키 없는 키는 막기
        page.click('#keysRows .keysrow[data-k="h2"] .minibtn')
        page.wait_for_timeout(200)
        page.keyboard.press("KeyK")
        page.wait_for_timeout(300)
        check("수식 키 없는 단일 키는 거부 + 안내", "⌥" in page.inner_text("#keysNote"), page.inner_text("#keysNote"))
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        check("거부 후 원래 단축키 유지(⌥2)",
              page.inner_text('#keysRows .keysrow[data-k="h2"] .keybadge').strip() == "⌥2",
              page.inner_text('#keysRows .keysrow[data-k="h2"] .keybadge'))

        # 새로고침 후 유지 + 바뀐 단축키 동작
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(900)
        page.click("#input")
        page.keyboard.press("Alt+Digit0")
        page.wait_for_timeout(150)
        page.keyboard.press("Alt+Digit1")
        page.wait_for_timeout(200)
        check("예전 ⌥1 은 더 이상 동작 안 함",
              page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed") == "false",
              page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed"))
        page.keyboard.press("Alt+KeyN")
        page.wait_for_timeout(250)
        check("새로고침 후 바꾼 ⌥N 유지 · 동작",
              page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed") == "true",
              page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed"))
        page.press("#input", "Alt+Digit0")
        page.wait_for_timeout(150)

        # 기본값 복원
        page.click("#keysBtn")
        page.wait_for_timeout(400)
        page.click("#keysReset")
        page.wait_for_timeout(400)
        check("기본값 복원(⌥1)", page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge').strip() == "⌥1",
              page.inner_text('#keysRows .keysrow[data-k="h1"] .keybadge'))
        page.click("#keysClose")
        page.wait_for_timeout(300)
        page.click("#input")
        page.keyboard.press("Alt+Digit1")
        page.wait_for_timeout(200)
        check("복원 후 ⌥1 동작", page.get_attribute('#hpick .hbtn[data-h="tomorrow"]', "aria-pressed") == "true")
        page.press("#input", "Alt+Digit0")
        page.wait_for_timeout(150)

        check("데스크톱: 콘솔 에러 0", len(errs) == 0, errs[:4])
        page.screenshot(path=os.path.join(SHOTS, "desktop_final.png"))
        ctx.close()

        # ───────────── 3. 모바일 390×844 ─────────────
        ctx = mac_ctx(browser, 390, 844)
        page = ctx.new_page()
        merrs = []
        page.on("console", lambda m: merrs.append(m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: merrs.append("pageerror: " + str(e)))
        seed(page, legacy_state())
        check_spacing(page, "390×844", False)
        check("모바일: 단축키 버튼 숨김", not page.is_visible("#keysBtn"))
        check("모바일: 단축키 힌트 숨김", page.evaluate(
            "getComputedStyle(document.querySelector('#hpick .keytip')).display") == "none")
        check("모바일: 사진 버튼 보임", page.is_visible("#attachBtn"))
        # 모바일 붙여넣기 → 저장 → 카드
        b64 = base64.b64encode(open(imgs[2], "rb").read()).decode()
        page.click("#input")
        page.evaluate("""async (b64) => {
          const bin = atob(b64); const buf = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
          const file = new File([buf], 'm.png', {type:'image/png'});
          const dt = new DataTransfer(); dt.items.add(file);
          document.getElementById('input').dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles:true, cancelable:true}));
        }""", b64)
        page.wait_for_selector("#draftImgs .dthumb", timeout=8000)
        page.fill("#input", "폰에서 붙인 사진")
        page.press("#input", "Enter")
        page.wait_for_timeout(900)
        check("모바일: 사진 메모 저장", page.locator(".item .thumb").count() == 1, page.locator(".item .thumb").count())
        check("모바일: 사진 카드가 폭 안에 들어옴", page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth + 1"))
        page.screenshot(path=os.path.join(OUT, "memo_img_mobile.png"))
        check("모바일: 콘솔 에러 0", len(merrs) == 0, merrs[:4])
        ctx.close()

        browser.close()

    bad = [r for r in results if not r[1]]
    print("\n===== %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for name, ok, detail in bad:
        print("FAILED:", name, detail)
    return 1 if bad else 0


if __name__ == "__main__":
    if not BASE:
        serve()
    sys.exit(run())
