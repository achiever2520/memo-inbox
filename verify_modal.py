"""메모 인박스 — 넓은 화면(데스크톱·맥북) 중앙 모달 검증.

확인하는 것
- 1440x900: 메모 편집·꼬리표 관리·도움말 시트가 화면 정중앙의 세로 직사각형 카드로 뜬다
  (가로 560px, 최대 높이 min(88vh,820px), 둥근 모서리 22px, 아래에서 올라오지 않음)
- 닫힌 시트는 화면 가운데 클릭을 가로채지 않는다(pointer-events/visibility)
- 720px 경계: 719px 이하는 기존 바텀시트, 720px 이상은 중앙 모달
- 모바일 390x844는 기존 바텀시트 그대로(하단 밀착·위쪽 모서리만 둥글게·그랩 핸들 보임)
- 로그인 모달도 720px 이상에서 중앙 정렬
- 콘솔 오류 0

실행
  python3 projects/memo-inbox/verify_modal.py
  MEMO_BASE=https://achiever2520.github.io/memo-inbox/ \\
    python3 projects/memo-inbox/verify_modal.py        # 라이브
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8778
BASE = os.environ.get("MEMO_BASE", "")
OUT = "/workspace/downloads"
SHOTS = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)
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


def url():
    return BASE or f"http://127.0.0.1:{PORT}/index.html"


def page_of(browser, w, h, errs):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(url(), wait_until="load")
    page.wait_for_timeout(900)
    return ctx, page


def add_memos(page, texts):
    for t in texts:
        page.fill("#input", t)
        page.wait_for_timeout(60)
        page.press("#input", "Enter")
        page.wait_for_timeout(220)


def box(page, sel):
    return page.evaluate("""(sel) => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return {
        left:r.left, right:r.right, top:r.top, bottom:r.bottom,
        width:r.width, height:r.height,
        cx:(r.left + r.right) / 2, cy:(r.top + r.bottom) / 2,
        vw:window.innerWidth, vh:window.innerHeight,
        radius:cs.borderTopLeftRadius, radiusBottom:cs.borderBottomLeftRadius,
        shadow:cs.boxShadow, transform:cs.transform, position:cs.position,
        padding:cs.padding, grab:cs.display
      };
    }""", sel)


def grab_display(page, sheet_id):
    return page.evaluate("""(id) => {
      const g = document.querySelector('#' + id + ' .grab');
      return g ? getComputedStyle(g).display : 'none';
    }""", sheet_id)


def centered(b, tol_x=2.5, tol_y=2.5):
    return (abs(b["cx"] - b["vw"] / 2) <= tol_x) and (abs(b["cy"] - b["vh"] / 2) <= tol_y)


def fy(b):
    return (f"cx={b['cx']:.1f}/{b['vw']/2:.0f} cy={b['cy']:.1f}/{b['vh']/2:.0f} "
            f"w={b['width']:.0f} h={b['height']:.0f} bottom={b['bottom']:.0f}/{b['vh']}")


def set_local(page, items):
    """이 기기 저장소에 메모를 심고 새로고침 (스크린샷을 실제 메모로 채우기)"""
    page.evaluate("""(items) => {
      localStorage.clear();
      const now = Date.now();
      const list = items.map((t, i) => ({
        id: 'seed' + i, text: t, tags: [], pinned: false, done: false,
        created: now - i * 60000, upd: now - i * 60000
      }));
      localStorage.setItem('memo_inbox_v1', JSON.stringify({
        v: 1, updatedAt: now, items: list, deleted: {}
      }));
    }""", items)
    page.reload(wait_until="load")
    page.wait_for_timeout(600)


SEEDS = [
    "릴스 후킹 첫 문장 다시 써보기 — 3초 안에 멈추게",
    "미스터카츠 이중결제 환불 문의 전화해야 해",
    "잘되는 계정은 결국 본질을 반복한다는 걸 느꼈다",
    "훅팟 B2B 가격 구조 다시 잡기",
    "내일 카페에서 옷 사야지 #쇼핑",
]


def run(pw):
    browser = pw.chromium.launch()

    # ─────────────────── 1. 데스크톱 1440x900 ───────────────────
    derrs = []
    dctx, dp = page_of(browser, 1440, 900, derrs)
    set_local(dp, SEEDS)

    # 메모 편집 시트
    dp.locator(".item").first.locator(".txt").click()
    dp.wait_for_timeout(450)
    check("데스크톱: 편집 시트 열림", dp.locator("#editSheet.open").count() == 1)
    b = box(dp, "#editSheet")
    check("데스크톱 편집: 화면 정중앙", centered(b), fy(b))
    check("데스크톱 편집: 가로 560px 카드", 558 <= b["width"] <= 562, b["width"])
    check("데스크톱 편집: 세로 카드(높이>가로의 0.8배)", b["height"] > b["width"] * 0.8, b["height"])
    check("데스크톱 편집: 최대 높이 88vh(820px) 이하", b["height"] <= min(0.88 * b["vh"], 820) + 1, b["height"])
    ets = dp.evaluate("""() => {
      const ta = document.getElementById('editText'); const cs = getComputedStyle(ta);
      return {h: ta.offsetHeight, min: cs.minHeight, max: cs.maxHeight, resize: cs.resize};
    }""")
    check("데스크톱 편집: 본문 칸 높이 200px 이상", ets["h"] >= 200, ets)
    check("데스크톱 편집: 본문 칸 max-height 45vh", ets["max"].endswith("px") and abs(float(ets["max"][:-2]) - 0.45 * b["vh"]) < 2, ets["max"])
    check("데스크톱 편집: 본문 칸 세로 크기 조절 가능(resize:vertical)", ets["resize"] == "vertical", ets["resize"])
    check("데스크톱 편집: 네 모서리 둥글게(22px)", b["radius"] == "22px" and b["radiusBottom"] == "22px",
          f"{b['radius']}/{b['radiusBottom']}")
    check("데스크톱 편집: 떠 있는 그림자(60px)", "60px" in b["shadow"], b["shadow"][:60])
    check("데스크톱 편집: 하단 밀착 아님(bottom < 화면높이)", b["bottom"] < b["vh"] - 40, f"{b['bottom']:.0f}/{b['vh']}")
    check("데스크톱 편집: 그랩 핸들 숨김", grab_display(dp, "editSheet") == "none", grab_display(dp, "editSheet"))
    check("데스크톱 편집: 저장·닫기 버튼이 화면 안",
          dp.evaluate("""() => {
            const r = document.getElementById('editSave').getBoundingClientRect();
            return r.bottom <= window.innerHeight + 1 && r.top >= -1 && r.right <= window.innerWidth + 1;
          }"""))
    check("데스크톱 편집: 배경 스크림 표시",
          dp.evaluate("getComputedStyle(document.getElementById('scrim')).opacity") != "0")
    dp.screenshot(path=os.path.join(OUT, "memo_desktop_modal_edit.png"))
    dp.screenshot(path=os.path.join(SHOTS, "memo_desktop_modal_edit.png"))

    # Esc: 고치기 본문에 커서가 있으면 한 번은 커서만 빼고(⌥1·⌘↵ 로 이어 쓰라고), 한 번 더 누르면 닫힌다
    dp.keyboard.press("Escape")
    dp.wait_for_timeout(300)
    check("데스크톱: Esc 한 번은 커서만 빠짐(시트 유지)", dp.locator("#editSheet.open").count() == 1)
    dp.keyboard.press("Escape")
    dp.wait_for_timeout(500)
    check("데스크톱: Esc로 편집 시트 닫힘", dp.locator("#editSheet.open").count() == 0)
    hit = dp.evaluate("""() => {
      const el = document.elementFromPoint(window.innerWidth/2, window.innerHeight/2);
      return el ? (el.closest('.sheet') ? 'sheet' : (el.id || el.className || el.tagName)) : 'none';
    }""")
    check("데스크톱: 닫힌 시트가 가운데 클릭을 가로채지 않음", hit != "sheet", hit)
    check("데스크톱: 닫힌 시트는 화면에서 숨김(visibility)",
          dp.evaluate("getComputedStyle(document.getElementById('editSheet')).visibility") == "hidden")

    # 다시 열면 제자리에서 뜨는지 (0.96 → 1 스케일 애니메이션)
    dp.locator(".item").first.locator(".txt").click()
    dp.wait_for_timeout(60)
    mid = box(dp, "#editSheet")
    dp.wait_for_timeout(450)
    done = box(dp, "#editSheet")
    check("데스크톱: 열릴 때 살짝 작게 시작해 제자리로", mid["width"] < done["width"] + 0.5 and mid["width"] > 0,
          f"{mid['width']:.1f} → {done['width']:.1f}")
    dp.keyboard.press("Escape")
    dp.wait_for_timeout(150)
    dp.keyboard.press("Escape")
    dp.wait_for_timeout(450)

    # 꼬리표 관리 시트
    dp.click("#filters .chip.manage")
    dp.wait_for_timeout(450)
    check("데스크톱: 꼬리표 관리 시트 열림", dp.locator("#tagsSheet.open").count() == 1)
    b = box(dp, "#tagsSheet")
    check("데스크톱 꼬리표: 화면 정중앙", centered(b), fy(b))
    check("데스크톱 꼬리표: 가로 560px 카드", 558 <= b["width"] <= 562, b["width"])
    check("데스크톱 꼬리표: 최대 높이 88vh(820px) 이하", b["height"] <= min(0.88 * b["vh"], 820) + 1, b["height"])
    check("데스크톱 꼬리표: 네 모서리 둥글게(22px)", b["radius"] == "22px", b["radius"])
    check("데스크톱 꼬리표: 세로 넘침 없음(내용은 카드 안에서 스크롤)",
          dp.evaluate("""() => {
            const s = document.getElementById('tagsSheet');
            const r = s.getBoundingClientRect();
            return r.top >= -1 && r.bottom <= window.innerHeight + 1;
          }"""), fy(b))
    check("데스크톱 꼬리표: 그랩 핸들 숨김", grab_display(dp, "tagsSheet") == "none")
    check("데스크톱 꼬리표: 내용이 길어도 닫기 버튼은 카드 아래에 보임",
          dp.evaluate("""() => {
            const c = document.getElementById('tagsSheet').getBoundingClientRect();
            const b = document.getElementById('tagsClose').getBoundingClientRect();
            return b.top >= c.top && b.bottom <= c.bottom + 1 && b.bottom <= window.innerHeight + 1 && b.width > 40;
          }"""))
    dp.screenshot(path=os.path.join(OUT, "memo_desktop_modal_tags.png"))
    dp.screenshot(path=os.path.join(SHOTS, "memo_tags_desktop_modal.png"))

    # 꼬리표 시트에서도 실제 조작이 되는지 (모달 안 입력·버튼)
    dp.fill("#newTagName", "운동")
    dp.fill("#newTagKw", "필라테스,헬스")
    dp.click("#newTagAdd")
    dp.wait_for_timeout(350)
    check("데스크톱 꼬리표: 모달 안에서 추가 동작",
          dp.evaluate("""() => [...document.querySelectorAll('#tagsList .tagrow')].some(r => r.dataset.key === '운동')"""))
    dp.click("#tagsClose")
    dp.wait_for_timeout(450)
    check("데스크톱: 꼬리표 시트 닫힘", dp.locator("#tagsSheet.open").count() == 0)

    # 도움말 시트
    dp.click("#helpBtn")
    dp.wait_for_timeout(450)
    b = box(dp, "#helpSheet")
    check("데스크톱 도움말: 화면 정중앙", centered(b), fy(b))
    check("데스크톱 도움말: 최대 높이 88vh(820px) 이하", b["height"] <= min(0.88 * b["vh"], 820) + 1, b["height"])
    check("데스크톱 도움말: 내용이 길면 카드 안에서 스크롤",
          dp.evaluate("""() => {
            const s = document.getElementById('helpSheet');
            return s.scrollHeight >= s.clientHeight && s.getBoundingClientRect().bottom <= window.innerHeight + 1;
          }"""),
          dp.evaluate("""() => { const s = document.getElementById('helpSheet');
            return s.scrollHeight + '/' + s.clientHeight; }"""))
    dp.screenshot(path=os.path.join(SHOTS, "memo_desktop_modal_help.png"))
    check("데스크톱 도움말: 내용이 길어도 닫기 버튼은 카드 아래에 보임",
          dp.evaluate("""() => {
            const c = document.getElementById('helpSheet').getBoundingClientRect();
            const b = document.getElementById('helpClose').getBoundingClientRect();
            return b.top >= c.top && b.bottom <= c.bottom + 1 && b.bottom <= window.innerHeight + 1;
          }"""))
    dp.click("#helpClose")
    dp.wait_for_timeout(450)

    # 로그인 모달도 중앙
    dp.click("#authBtn")
    dp.wait_for_timeout(500)
    check("데스크톱: 로그인 모달 열림", dp.locator("#authModal.open").count() == 1)
    mb = box(dp, "#authModal .modal-card")
    check("데스크톱 로그인: 가로 가운데", abs(mb["cx"] - mb["vw"] / 2) <= 2.5, fy(mb))
    check("데스크톱 로그인: 화면 안에", mb["top"] >= -1 and mb["bottom"] <= mb["vh"] + 1, fy(mb))
    check("데스크톱 로그인: 네 모서리 둥글게(22px)", mb["radius"] == "22px", mb["radius"])
    dp.screenshot(path=os.path.join(SHOTS, "memo_desktop_modal_auth.png"))
    dp.keyboard.press("Escape")
    dp.wait_for_timeout(400)

    check("데스크톱: 가로 넘침 없음",
          dp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    check("데스크톱: JS 오류 없음", len(derrs) == 0, derrs[:3])
    dctx.close()

    # ─────────────────── 2. 720px 경계 ───────────────────
    berrs = []
    bctx, bp = page_of(browser, 719, 900, berrs)
    set_local(bp, SEEDS)
    bp.locator(".item").first.locator(".txt").click()
    bp.wait_for_timeout(450)
    b = box(bp, "#editSheet")
    check("719px: 아직 바텀시트(하단 밀착·전체 폭)",
          abs(b["bottom"] - b["vh"]) <= 1.5 and b["left"] <= 1 and b["width"] >= b["vw"] - 1, fy(b))
    check("719px: 위쪽 모서리만 둥글게(24px)", b["radius"] == "24px" and b["radiusBottom"] == "0px",
          f"{b['radius']}/{b['radiusBottom']}")
    bp.keyboard.press("Escape")
    bp.wait_for_timeout(150)
    bp.keyboard.press("Escape")
    bp.wait_for_timeout(400)
    bctx.close()

    bev = []
    cctx, cp = page_of(browser, 720, 900, bev)
    set_local(cp, SEEDS)
    cp.locator(".item").first.locator(".txt").click()
    cp.wait_for_timeout(450)
    b = box(cp, "#editSheet")
    check("720px: 중앙 모달로 바뀜", centered(b, 2.5, 2.5) and 558 <= b["width"] <= 562, fy(b))
    cp.screenshot(path=os.path.join(SHOTS, "memo_desktop_modal_720.png"))
    cctx.close()

    # ─────────────────── 4. 복사 시트(클립보드 막힌 화면) ───────────────────
    kerrs = []
    kctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2,
                               locale="ko-KR", timezone_id="Asia/Seoul")
    kp = kctx.new_page()
    kp.on("console", lambda m: kerrs.append("console: " + m.text) if m.type == "error" else None)
    kp.on("pageerror", lambda e: kerrs.append("pageerror: " + str(e)))
    # 클립보드가 막힌 화면을 흠내 낸다(그때 복사 시트가 뜼다)
    kp.add_init_script("Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('blocked')) } });"
                       " document.execCommand = () => false;")
    kp.goto(url(), wait_until="load")
    kp.wait_for_timeout(800)
    set_local(kp, SEEDS)
    kp.locator(".item").first.locator(".txt").click()
    kp.wait_for_timeout(450)
    kp.click("#copyBtn")
    kp.wait_for_timeout(800)
    check("데스크톱 복사 시트 열림(클립보드 막힌 화면)", kp.locator("#copySheet.open").count() == 1)
    b = box(kp, "#copySheet")
    check("데스크톱 복사: 화면 정중앙", centered(b), fy(b))
    check("데스크톱 복사: 가로 560px 카드", 558 <= b["width"] <= 562, b["width"])
    kp.screenshot(path=os.path.join(SHOTS, "memo_desktop_modal_copy.png"))
    kp.click("#copyClose")
    kp.wait_for_timeout(400)
    check("데스크톱 복사: 닫힘", kp.locator("#copySheet.open").count() == 0)
    kctx.close()

    # ─────────────────── 5. 모바일 390x844 (기존 유지) ───────────────────
    merrs = []
    mctx, mp = page_of(browser, 390, 844, merrs)
    set_local(mp, SEEDS)
    mp.locator(".item").first.locator(".txt").click()
    mp.wait_for_timeout(450)
    b = box(mp, "#editSheet")
    check("모바일: 바텀시트 그대로(하단 밀착·전체 폭)",
          abs(b["bottom"] - b["vh"]) <= 1.5 and b["left"] <= 1 and b["width"] >= b["vw"] - 1, fy(b))
    check("모바일: 위쪽 모서리만 둥글게(24px)", b["radius"] == "24px" and b["radiusBottom"] == "0px",
          f"{b['radius']}/{b['radiusBottom']}")
    check("모바일: 그랩 핸들 보임", grab_display(mp, "editSheet") != "none")
    mp.screenshot(path=os.path.join(OUT, "memo_mobile_modal_edit.png"))
    mp.keyboard.press("Escape")
    mp.wait_for_timeout(150)
    mp.keyboard.press("Escape")
    mp.wait_for_timeout(400)
    mp.click("#filters .chip.manage")
    mp.wait_for_timeout(450)
    b = box(mp, "#tagsSheet")
    check("모바일: 꼬리표 시트도 하단 밀착", abs(b["bottom"] - b["vh"]) <= 1.5, fy(b))
    mp.screenshot(path=os.path.join(OUT, "memo_mobile_modal_tags.png"))
    check("모바일: JS 오류 없음", len(merrs) == 0, merrs[:3])
    mctx.close()

    browser.close()


def main():
    httpd = None if BASE else serve()
    try:
        with sync_playwright() as pw:
            run(pw)
    finally:
        if httpd:
            httpd.shutdown()
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\n===== {passed}/{len(results)} PASS =====")
    if passed != len(results):
        for name, ok, detail in results:
            if not ok:
                print("  FAIL", name, "|", detail)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
