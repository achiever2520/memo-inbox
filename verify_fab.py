"""메모 인박스 v12 검증 — 우측 하단 글쓰기(FAB) · 바로 쓰기 시트 · 기존 데이터 보존.

- 모바일 390×844 / 데스크톱 1280×800 에서 FAB가 56px 원형·우측 하단 고정으로 뜨고
  다른 버튼·카드에 가려지지 않는지 (elementFromPoint)
- 어느 스크롤 위치·시점 필터·검색·시트가 아닌 상태에서 누르면 바로 쓰기 시트가 열리고
  입력창에 즉시 커서가 가는지, Enter로 저장되는지
- 상단 입력창(초안)에 쓰던 글이 FAB 저장 때문에 사라지지 않는지
- 새로고침 후에도 기존 메모(memo_inbox_v1)·꼬리표·목표가 100% 그대로인지
- 시트가 열린 동안 FAB는 숨고, Esc·닫기로 닫히는지
- 콘솔 에러 0건

실행:  python3 projects/memo-inbox/verify_fab.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads"
SHOTS = os.path.join(OUT, "memo-inbox-fab")
os.makedirs(SHOTS, exist_ok=True)
PORT = 8791
BASE = "http://127.0.0.1:%d/index.html" % PORT

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def open_ctx(browser, width, height, mobile=False):
    ctx = browser.new_context(viewport={"width": width, "height": height},
                              device_scale_factor=1, is_mobile=mobile, has_touch=mobile,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.console_errors = []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
    return ctx, page


SEED = {
    "v": 3, "updatedAt": 1700000000000,
    "items": [
        {"id": "m1", "text": "예전에 적어 둔 메모 하나 — 릴스 후킹 다시 보기", "tags": ["콘텐츠소재"],
         "created": 1700000000000, "upd": 1700000000000, "done": False, "pinned": False},
        {"id": "m2", "text": "예전 메모 둘 — 미스터카츠 환불 전화", "tags": ["할일"],
         "created": 1700000001000, "upd": 1700000001000, "done": False, "pinned": True},
        {"id": "m3", "text": "예전 메모 셋 — 이번 주 목표 정리", "tags": ["할일"],
         "created": 1700000002000, "upd": 1700000002000, "done": True, "pinned": False, "horizon": "week"},
    ],
    "deleted": {},
    "goals": {"weekly": {"text": "이번 주는 훅팟 하나만", "at": 1700000000000},
              "steps": ["1단계", "", "", "", "", "", "", "", ""], "stepsAt": 1, "year": [], "yearAt": 0, "updatedAt": 1700000000000},
    "rules": [], "rulesUpdatedAt": 0,
}


def seed(page):
    page.evaluate("s => localStorage.setItem('memo_inbox_v1', JSON.stringify(s))", SEED)


def fab_geom(page):
    return page.evaluate("""() => {
        const el = document.getElementById('fabWrite');
        if (!el) return null;
        const b = el.getBoundingClientRect();
        const cs = getComputedStyle(el);
        const hit = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        return {w: Math.round(b.width), h: Math.round(b.height),
                right: Math.round(window.innerWidth - b.right), bottom: Math.round(window.innerHeight - b.bottom),
                pos: cs.position, vis: cs.visibility, op: cs.opacity,
                hitSelf: !!hit && (hit === el || el.contains(hit)),
                hitTag: hit ? (hit.id || hit.className || hit.tagName) : null,
                scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
    }""")


def fab_ok(g, tag):
    ok = bool(g) and g["w"] == 56 and g["h"] == 56 and g["pos"] == "fixed" and g["vis"] == "visible" \
        and g["op"] in ("1", "") and g["hitSelf"] and 8 <= g["right"] <= 34 and 8 <= g["bottom"] <= 34
    check(tag + ": FAB 56px 원형 · 우측 하단 고정 · 가려지지 않음", ok, g)
    return ok


def run():
    httpd = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ═════════ 모바일 ═════════
        ctx, page = open_ctx(browser, 390, 844, mobile=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#feed")
        page.wait_for_timeout(500)
        seed(page)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".item", timeout=8000)
        page.wait_for_timeout(400)

        check("모바일: 기존 메모 3개 그대로 열림", page.locator(".item").count() == 3, page.locator(".item").count())
        g = fab_geom(page)
        fab_ok(g, "모바일")
        check("모바일: FAB가 가로를 밀지 않음", g and g["scrollW"] <= g["innerW"] + 1, g and "%s/%s" % (g["scrollW"], g["innerW"]))
        page.screenshot(path=os.path.join(SHOTS, "memo_fab_mobile.png"))

        # 맨 아래로 스크롤해도 그 자리
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(400)
        g2 = fab_geom(page)
        check("모바일: 아래로 스크롤해도 FAB 그 자리", g2 and g2["hitSelf"], g2)

        # FAB → 시트 · 자동 포커스
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open", timeout=5000)
        page.wait_for_timeout(300)
        check("모바일: FAB 누르면 바로 쓰기 시트가 열림", page.is_visible("#quickSheet"), True)
        check("모바일: 입력창 자동 포커스", page.evaluate("() => document.activeElement && document.activeElement.id") == "quickText",
              page.evaluate("() => document.activeElement && document.activeElement.id"))
        check("모바일: 시트가 열리면 FAB는 숨음",
              page.evaluate("() => { var f = document.getElementById('fabWrite'); return getComputedStyle(f).opacity === '0' || getComputedStyle(f).pointerEvents === 'none'; }"), True)
        check("모바일: 뒤 페이지 스크롤 잠김", page.evaluate("() => getComputedStyle(document.body).position === 'fixed'"), 
              page.evaluate("() => getComputedStyle(document.body).position"))
        page.screenshot(path=os.path.join(SHOTS, "memo_fab_mobile_sheet.png"))

        # 꼬리표 미리보기 — 상단 입력창과 같은 규칙으로 나오는지
        SAMPLE = "내일 미스터카츠 환불 전화해야 해"
        page.fill("#input", SAMPLE)
        page.wait_for_timeout(200)
        top_hint = page.inner_text("#hint")
        page.fill("#quickText", SAMPLE)
        page.wait_for_timeout(200)
        hint = page.inner_text("#quickHint")
        check("모바일: 담기 전 자동 꼬리표 미리보기(상단 입력창과 같은 규칙)",
              "#" in hint and "#" in top_hint and
              [w for w in hint.split() if w.startswith("#")] == [w for w in top_hint.split() if w.startswith("#")],
              "%s | %s" % (hint, top_hint))
        page.fill("#input", "")
        page.fill("#quickText", "릴스 후킹 첫 문장 다시 써보기")
        page.wait_for_timeout(200)

        page.press("#quickText", "Enter")
        page.wait_for_timeout(400)
        check("모바일: Enter로 저장되고 시트 닫힘",
              page.evaluate("() => !document.getElementById('quickSheet').classList.contains('open')"), True)
        check("모바일: 새 메모가 목록에 담김", page.locator(".item").count() == 4, page.locator(".item").count())
        items = page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1')).items")
        newitem = next((i for i in items if i["text"].startswith("릴스 후킹")), {})
        check("모바일: 저장 형식이 기존 메모와 동일(키 구조 그대로)",
              set(["id", "text", "tags", "created", "upd", "done", "pinned"]).issubset(set(newitem.keys())),
              list(newitem.keys()))
        check("모바일: 기존 메모 3개 그대로 남아 있음",
              sorted([i["id"] for i in items if i["id"] in ("m1", "m2", "m3")]) == ["m1", "m2", "m3"], [i["id"] for i in items])

        # 상단 입력창 초안 보존
        page.fill("#input", "상단에 쓰다 만 글")
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open")
        page.wait_for_timeout(250)
        page.fill("#quickText", "FAB에서 쓴 두 번째 메모")
        page.press("#quickText", "Enter")
        page.wait_for_timeout(400)
        check("모바일: 상단 입력창에 쓰던 글이 사라지지 않음", page.input_value("#input") == "상단에 쓰다 만 글",
              page.input_value("#input"))
        check("모바일: FAB 메모도 저장됨", page.locator(".item").count() == 5, page.locator(".item").count())

        # 상단 입력창 그대로 동작
        page.fill("#input", "상단 입력창도 그대로 동작")
        page.press("#input", "Enter")
        page.wait_for_timeout(350)
        check("모바일: 기존 상단 입력창 그대로 동작", page.locator(".item").count() == 6, page.locator(".item").count())

        # Esc로 닫기 · 내용 유지
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open")
        page.fill("#quickText", "Esc로 닫아도 남는 글")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        check("모바일: Esc로 시트 닫힘",
              page.evaluate("() => !document.getElementById('quickSheet').classList.contains('open')"), True)
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open")
        page.wait_for_timeout(200)
        page.click("#quickClose")
        page.wait_for_timeout(300)
        check("모바일: 닫기 버튼으로 시트 닫힘",
              page.evaluate("() => !document.getElementById('quickSheet').classList.contains('open')"), True)

        # 데이터 보존 — 새로고침
        before = page.evaluate("() => localStorage.getItem('memo_inbox_v1')")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".item", timeout=8000)
        page.wait_for_timeout(500)
        check("새로고침: 메모 개수 그대로", page.locator(".item").count() == 6, page.locator(".item").count())
        check("새로고침: 로컬 저장 원문 그대로", page.evaluate("() => localStorage.getItem('memo_inbox_v1')") == before, "변경됨")
        goals = page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1')).goals")
        check("새로고침: 이번 주 한 문장 보존", (goals.get("weekly") or {}).get("text") == "이번 주는 훅팟 하나만", goals.get("weekly"))
        check("새로고침: 9단계 목표 보존", (goals.get("steps") or [""])[0] == "1단계", goals.get("steps"))
        check("새로고침: 고정·완료 상태 보존",
              page.evaluate("() => { var s = JSON.parse(localStorage.getItem('memo_inbox_v1')); var m2 = s.items.find(i=>i.id==='m2'); var m3 = s.items.find(i=>i.id==='m3'); return m2.pinned === true && m3.done === true; }"), True)

        # 시점 필터·검색 중에도 FAB 동작
        page.click("#searchBtn")
        page.wait_for_timeout(250)
        g3 = fab_geom(page)
        check("모바일: 검색창이 열려도 FAB 가려지지 않음", g3 and g3["hitSelf"], g3)
        page.fill("#searchInput", "예전")
        page.wait_for_timeout(300)
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open")
        page.wait_for_timeout(250)
        check("모바일: 검색 중에도 바로 쓰기 열림·포커스",
              page.evaluate("() => document.activeElement.id") == "quickText", True)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)

        errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]
        check("모바일: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ═════════ 데스크톱 ═════════
        ctx, page = open_ctx(browser, 1280, 800)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#feed")
        page.wait_for_timeout(400)
        seed(page)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".item", timeout=8000)
        page.wait_for_timeout(400)

        g = fab_geom(page)
        fab_ok(g, "데스크톱")
        page.screenshot(path=os.path.join(SHOTS, "memo_fab_desktop.png"))
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open")
        page.wait_for_timeout(350)
        check("데스크톱: 시트 열림 · 자동 포커스",
              page.evaluate("() => document.activeElement.id") == "quickText", True)
        box = page.evaluate("""() => { const b = document.getElementById('quickSheet').getBoundingClientRect();
            return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height)}; }""")
        centered = abs(box["x"] + box["w"] / 2 - 640) < 40
        check("데스크톱: 화면 가운데 모달(560px급)", centered and 480 <= box["w"] <= 620, box)
        page.screenshot(path=os.path.join(SHOTS, "memo_fab_desktop_sheet.png"))
        page.fill("#quickText", "데스크톱에서 FAB로 쓴 메모")
        page.click("#quickSave")
        page.wait_for_timeout(400)
        check("데스크톱: 담기 버튼으로 저장", page.locator(".item").count() == 4, page.locator(".item").count())
        errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]
        check("데스크톱: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ═════════ 아주 좁은 화면 360 ═════════
        ctx, page = open_ctx(browser, 360, 740, mobile=True)
        page.goto(BASE, wait_until="domcontentloaded")
        page.wait_for_selector("#feed")
        page.wait_for_timeout(400)
        g = fab_geom(page)
        fab_ok(g, "360px")
        check("360px: 가로 넘침 없음", g and g["scrollW"] <= g["innerW"] + 1, g and "%s/%s" % (g["scrollW"], g["innerW"]))
        page.close(); ctx.close()

        browser.close()

    httpd.shutdown()

    ok = sum(1 for r in results if r[1])
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    for name, good, detail in results:
        if not good:
            print("  FAILED:", name, "|", detail)
    print("스크린샷:", SHOTS)
    return 0 if ok == len(results) else 1


def isinstance_list(v):
    return isinstance(v, list) and len(v) > 0


if __name__ == "__main__":
    raise SystemExit(run())
