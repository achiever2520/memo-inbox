"""배포된 라이브 메모 인박스 v13 검증 — 상단 카드·iOS 키보드·우측 상단 ✓ 저장.

https://achiever2520.github.io/memo-inbox/ 를 390×844 · 390×480(키보드 가시영역) ·
visualViewport 480 시뮬레이션에서 열어 확인하고 스크린샷을 downloads/memo-inbox-fab/에 저장한다.

실행:  python3 projects/memo-inbox/verify_live_v13.py
"""
import os
import urllib.request

from playwright.sync_api import sync_playwright

URL = "https://achiever2520.github.io/memo-inbox/"
SW = URL + "sw.js"
SHOTS = "/workspace/downloads/memo-inbox-fab"
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), str(detail)))
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)) if detail and not ok else ""))


SEED = {
    "v": 3, "updatedAt": 1700000000000,
    "items": [
        {"id": "m1", "text": "예전에 적어 둔 메모 하나 — 릴스 후킹 다시 보기", "tags": ["콘텐츠소재"],
         "created": 1700000000000, "upd": 1700000000000, "done": False, "pinned": False},
        {"id": "m2", "text": "예전 메모 둘 — 미스터카츠 환불 전화", "tags": ["할일"],
         "created": 1700000001000, "upd": 1700000001000, "done": False, "pinned": True},
    ],
    "deleted": {},
    "goals": {"weekly": {"text": "이번 주는 훅팟 하나만", "at": 1700000000000},
              "steps": ["1단계", "", "", "", "", "", "", "", ""], "stepsAt": 1, "year": [], "yearAt": 0, "updatedAt": 1700000000000},
    "rules": [], "rulesUpdatedAt": 0,
}

VV_SCRIPT = """
(() => {
  try {
    const fake = new EventTarget();
    fake.height = window.innerHeight; fake.width = window.innerWidth;
    fake.offsetTop = 0; fake.offsetLeft = 0; fake.scale = 1;
    Object.defineProperty(window, 'visualViewport', { configurable: true, get() { return fake; } });
    window.__fakeVV = fake;
    window.__setVV = (h, top) => { fake.height = h; fake.offsetTop = top; fake.dispatchEvent(new Event('resize')); };
  } catch (e) { window.__vvErr = String(e); }
})();
"""

IDS_QUICK = ["quickTitle", "quickText", "quickHint", "quickClose", "quickSave", "quickSaveTop"]


def load(page):
    page.goto(URL + "?v=" + str(os.getpid()), wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#feed", timeout=30000)
    page.wait_for_timeout(600)
    page.evaluate("s => localStorage.setItem('memo_inbox_v1', JSON.stringify(s))", SEED)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_selector(".item", timeout=15000)
    page.wait_for_timeout(500)


def geom(page, ids, top_off=0, vh=None):
    return page.evaluate(
        """([ids, topOff, vhArg]) => {
            const vh = vhArg || window.innerHeight, vw = window.innerWidth, items = {};
            for (const id of ids) {
              const el = document.getElementById(id), r = el.getBoundingClientRect();
              const cx = Math.min(Math.max(r.left + r.width/2, 1), vw - 1);
              const cy = Math.min(Math.max(r.top + r.height/2, 1), vh - 1);
              const hit = document.elementFromPoint(cx, cy);
              items[id] = {top: Math.round(r.top), bottom: Math.round(r.bottom),
                inView: r.top >= topOff - 0.5 && r.bottom <= topOff + vh + 0.5 && r.left >= -0.5 && r.right <= vw + 0.5,
                hitSelf: !!hit && (hit === el || el.contains(hit))};
            }
            const s = document.getElementById('quickSheet').getBoundingClientRect();
            return {sheet: {top: Math.round(s.top), bottom: Math.round(s.bottom), left: Math.round(s.left), right: Math.round(s.right)},
                    items: items, vh: vh, topOff: topOff, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
        }""",
        [ids, top_off, vh],
    )


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        html = r.read().decode("utf-8", "ignore")
        status = r.status
    check("라이브 HTTP 200 · quickSaveTop 포함", status == 200 and "quickSaveTop" in html, status)
    with urllib.request.urlopen(SW + "?t=" + str(os.getpid()), timeout=30) as r:
        sw = r.read().decode("utf-8", "ignore")
    check("라이브 sw.js 캐시 memo-inbox-v13", "memo-inbox-v13" in sw, sw.split("\n")[1] if sw else "")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # ── 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        load(page)
        check("라이브 390×844: 기존 메모 2개 그대로", page.locator(".item").count() == 2, page.locator(".item").count())
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open", timeout=8000)
        page.wait_for_timeout(450)
        g = geom(page, IDS_QUICK)
        check("라이브 390×844: 바로 쓰기 상단 카드 · 헤더/입력창/버튼 모두 보임",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 40 and g["sheet"]["bottom"] <= 844
              and all(v["inView"] and v["hitSelf"] for v in g["items"].values()), g["sheet"])
        page.screenshot(path=os.path.join(SHOTS, "live_mobile_390x844.png"))
        page.fill("#quickText", "라이브 상단 ✓로 담는 메모")
        page.click("#quickSaveTop")
        page.wait_for_timeout(500)
        check("라이브 390×844: 상단 ✓ → 저장·닫힘 · 메모 3개",
              page.evaluate("() => !document.getElementById('quickSheet').classList.contains('open')")
              and page.locator(".item").count() == 3, page.locator(".item").count())
        page.locator(".item", has_text="예전에 적어 둔 메모 하나").locator(".txt").click()
        page.wait_for_selector("#editSheet.open", timeout=5000)
        page.wait_for_timeout(450)
        page.fill("#editText", "라이브에서 고친 메모 — 상단 ✓로 저장\n" + "\n".join("줄 %d" % i for i in range(1, 16)))
        page.wait_for_timeout(250)
        page.evaluate("() => { const s = document.getElementById('editSheet'); s.scrollTop = s.scrollHeight; }")
        page.wait_for_timeout(350)
        st = page.evaluate("""() => {
            const s = document.getElementById('editSheet').getBoundingClientRect();
            const b = document.getElementById('editSaveTop').getBoundingClientRect();
            const hit = document.elementFromPoint(b.left + b.width/2, b.top + b.height/2);
            return {sheetTop: Math.round(s.top), btnTop: Math.round(b.top), btnBottom: Math.round(b.bottom),
                    scrollTop: document.getElementById('editSheet').scrollTop,
                    hitSelf: !!hit && (hit === document.getElementById('editSaveTop') || hit.closest('#editSaveTop') === document.getElementById('editSaveTop'))};
        }""")
        check("라이브 390×844: 메모 고치기 스크롤해도 헤더 ✓ sticky · 가림 없음",
              st["scrollTop"] > 0 and st["hitSelf"] and st["btnTop"] >= st["sheetTop"] - 1 and st["btnBottom"] <= st["sheetTop"] + 130, st)
        page.screenshot(path=os.path.join(SHOTS, "live_edit_sticky_390x844.png"))
        page.click("#editSaveTop")
        page.wait_for_timeout(450)
        check("라이브 390×844: 상세 상단 ✓ → 저장·닫힘",
              page.evaluate("() => !document.getElementById('editSheet').classList.contains('open')")
              and "라이브에서 고친 메모" in page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1')).items.find(i => i.id === 'm1').text"),
              "not saved")
        errs = [e for e in errs if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]
        check("라이브 390×844: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ── 390×480 (키보드 가시영역) ──
        ctx = browser.new_context(viewport={"width": 390, "height": 480}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        load(page)
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open", timeout=8000)
        page.wait_for_timeout(450)
        page.fill("#quickText", "라이브 키보드 390×480에서도 다 보임")
        page.wait_for_timeout(250)
        g = geom(page, IDS_QUICK)
        check("라이브 390×480: 바로 쓰기 시트 상단 카드 · 모든 요소 가시영역 안",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 30 and g["sheet"]["bottom"] <= 480
              and all(v["inView"] and v["hitSelf"] for v in g["items"].values()),
              {"sheet": g["sheet"], "bad": {k: v for k, v in g["items"].items() if not (v["inView"] and v["hitSelf"])}})
        page.screenshot(path=os.path.join(SHOTS, "live_keyboard_390x480.png"))
        errs = [e for e in errs if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]
        check("라이브 390×480: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        # ── visualViewport 480 mock on 390×844 ──
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(VV_SCRIPT)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(URL + "?vv=" + str(os.getpid()), wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("#feed", timeout=30000)
        page.wait_for_timeout(600)
        page.evaluate("s => localStorage.setItem('memo_inbox_v1', JSON.stringify(s))", SEED)
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector(".item", timeout=15000)
        page.wait_for_timeout(500)
        page.click("#fabWrite")
        page.wait_for_selector("#quickSheet.open", timeout=8000)
        page.wait_for_timeout(400)
        page.evaluate("() => window.__setVV(480, 0)")
        page.wait_for_timeout(400)
        g = geom(page, IDS_QUICK, 0, 480)
        check("라이브 visualViewport 480: 시트가 보이는 영역(0~480) 안 · 요소 가림 없음",
              g["sheet"]["top"] >= 0 and g["sheet"]["top"] <= 20 and g["sheet"]["bottom"] <= 480
              and all(v["inView"] and v["hitSelf"] for v in g["items"].values()),
              {"sheet": g["sheet"], "bad": {k: v for k, v in g["items"].items() if not (v["inView"] and v["hitSelf"])}})
        page.screenshot(path=os.path.join(SHOTS, "live_vv_mock_390x480.png"))
        errs = [e for e in errs if "favicon" not in e and "ERR_" not in e and "Failed to load resource" not in e]
        check("라이브 visualViewport: 콘솔 에러 0건", len(errs) == 0, errs[:3])
        page.close(); ctx.close()

        browser.close()

    ok = sum(1 for r in results if r[1])
    print("\n==== %d/%d PASS ====" % (ok, len(results)))
    for name, good, detail in results:
        if not good:
            print("  FAILED:", name, "|", detail)
    print("스크린샷:", SHOTS)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
