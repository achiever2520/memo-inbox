"""메모 인박스 v14 검증 — FAB 클릭 시 iOS 가상 키보드가 '즉시' 열리는지(동기 콜스택) + 데이터 100% 보존.

배경: 시트가 transform:translateY(-115%)로 화면 밖에 있거나 display:none이면 iOS WebKit이
      focus()를 무시해 키보드가 늦게(또는 전혀) 뜨지 않았다. 그래서
      · 화면 안에 늘 있는 2px 프록시(#iosFocusProxy)로 사용자 제스처 안에서 키보드 세션을 열고
      · 시트를 애니메이션 없이(.instant) 첫 프레임부터 화면 안에 놓고 강제 리플로우한 뒤
      · 같은 동기 콜스택에서 실제 입력칸(#quickText)으로 포커스를 넘긴다.

검증 항목
 1) #fabWrite 클릭 핸들러의 **동기 콜스택 마지막**(setTimeout·rAF 이전)에 이미
    document.activeElement.id === 'quickText' 이고 시트가 뷰포트 안에 있으며 visibility:visible
 2) page.click() 직후(대기 0ms)에도 같음 — 타이머에 기대지 않는다
 3) 닫기·저장 뒤에는 포커스가 프록시·입력칸에 남지 않고, 프록시에 글자가 새지 않음
 4) iOS visualViewport 시뮬레이션(높이 480·offsetTop 30)에서도 동기 오픈 + 가시영역 안
 5) 데스크톱 1280×800 중앙 모달에서도 동기 오픈
 6) WebKit(사파리 엔진)에서도 동기 오픈
 7) 기존 메모(memo_inbox_v1)·꼬리표·목표 100% 보존, 콘솔 에러 0

실행:  python3 projects/memo-inbox/verify_ios_keyboard.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = "/workspace/downloads"
SHOTS = os.path.join(OUT, "memo-inbox-ios-keyboard")
os.makedirs(SHOTS, exist_ok=True)
PORT = 8794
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
              "steps": ["1단계", "", "", "", "", "", "", "", ""], "stepsAt": 1, "year": [], "yearAt": 0,
              "updatedAt": 1700000000000},
    "rules": [], "rulesUpdatedAt": 0,
}

VV_SCRIPT = """
(() => {
  try {
    const fake = new EventTarget();
    fake.height = 480; fake.width = 390;
    fake.offsetTop = 30; fake.offsetLeft = 0; fake.scale = 1;
    Object.defineProperty(window, 'visualViewport', { configurable: true, get() { return fake; } });
    window.__fakeVV = fake;
  } catch (e) { window.__vvErr = String(e); }
})();
"""

# 클릭 핸들러의 동기 콜스택이 끝나는 순간의 상태를 그 자리에서 붙잡는다
# (앱 핸들러 뒤에 등록되므로 같은 click 디스패치 안에서 마지막에 실행된다)
SYNC_HOOK = """
() => {
  window.__sync = null;
  const fab = document.getElementById('fabWrite');
  if (!fab || fab.__hooked) return;
  fab.__hooked = true;
  fab.addEventListener('click', function () {
    const sheet = document.getElementById('quickSheet');
    const ta = document.getElementById('quickText');
    const proxy = document.getElementById('iosFocusProxy');
    const r = sheet.getBoundingClientRect();
    const cs = getComputedStyle(sheet);
    const vv = window.visualViewport;
    window.__sync = {
      active: document.activeElement ? document.activeElement.id : null,
      taFocused: document.activeElement === ta,
      proxyFocused: document.activeElement === proxy,
      top: Math.round(r.top), bottom: Math.round(r.bottom),
      left: Math.round(r.left), right: Math.round(r.right),
      vh: window.innerHeight, vw: window.innerWidth,
      vvTop: vv ? Math.round(vv.offsetTop) : null,
      vvH: vv ? Math.round(vv.height) : null,
      vis: cs.visibility, display: cs.display, opacity: cs.opacity,
      transitionDur: (cs.transitionDuration || '').split(',')[0].trim(),
      instant: sheet.classList.contains('instant'),
      proxyText: proxy ? proxy.value : 'MISSING'
    };
  }, false);
}
"""

LIVE_STATE = """
() => {
  const sheet = document.getElementById('quickSheet');
  const ta = document.getElementById('quickText');
  const proxy = document.getElementById('iosFocusProxy');
  const r = sheet.getBoundingClientRect();
  const cs = getComputedStyle(sheet);
  return {
    active: document.activeElement ? document.activeElement.id : null,
    taFocused: document.activeElement === ta,
    proxyFocused: document.activeElement === proxy,
    top: Math.round(r.top), bottom: Math.round(r.bottom),
    vh: window.innerHeight,
    vis: cs.visibility, display: cs.display, opacity: cs.opacity,
    instant: sheet.classList.contains('instant'),
    proxyText: proxy ? proxy.value : 'MISSING'
  };
}
"""

PROXY_STYLE = """
() => {
  const p = document.getElementById('iosFocusProxy');
  if (!p) return null;
  const cs = getComputedStyle(p);
  const r = p.getBoundingClientRect();
  return {
    tag: p.tagName, pos: cs.position, op: cs.opacity, w: Math.round(r.width), h: Math.round(r.height),
    fs: cs.fontSize, pe: cs.pointerEvents, vis: cs.visibility, display: cs.display,
    tabindex: p.getAttribute('tabindex'), aria: p.getAttribute('aria-hidden'),
    inView: r.top >= 0 && r.left >= 0 && r.bottom <= window.innerHeight && r.right <= window.innerWidth,
    hitIsSelf: (function () {
      const hit = document.elementFromPoint(1, 1);
      return hit === p;
    })()
  };
}
"""


def sync_ok(s, label, extra=""):
    ok = bool(s) and s["active"] == "quickText" and not s["proxyFocused"] \
        and s["top"] >= 0 and s["bottom"] <= s["vh"] and s["vis"] == "visible" and s["display"] != "none"
    if "vv" in extra:
        ok = ok and s["vvH"] is not None and s["bottom"] <= s["vvTop"] + s["vvH"]
    check(label + ": 클릭 동기 콜스택 안에서 이미 quickText 포커스 · 시트가 뷰포트 안(visibility:visible)",
          ok, s)
    check(label + ": 동기 오픈은 애니메이션 없이(.instant · transition 0s) — 첫 프레임부터 화면 안",
          bool(s) and s["instant"] and s["transitionDur"] in ("0s", "0ms"), s and {k: s[k] for k in ("instant", "transitionDur")})
    return ok


def run():
    httpd = serve()
    total = 0
    with sync_playwright() as pw:
        engines = []
        for engine_name in ("chromium", "webkit"):
            try:
                engines.append((engine_name, getattr(pw, engine_name).launch()))
            except Exception as e:
                print("SKIP %s — 이 환경에서 실행 불가(%s)" % (engine_name, str(e).splitlines()[0][:80]))
        for engine_name, browser in engines:

            # ───────── ① 모바일 390×844 ─────────
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                      is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
            page = ctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            page.goto(BASE, wait_until="domcontentloaded")
            page.wait_for_selector("#feed")
            page.wait_for_timeout(400)
            page.evaluate("s => localStorage.setItem('memo_inbox_v1', JSON.stringify(s))", SEED)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".item", timeout=8000)
            page.wait_for_timeout(300)
            tag = engine_name + " 모바일390"

            check(tag + ": 기존 메모 3개 그대로 열림", page.locator(".item").count() == 3, page.locator(".item").count())

            ps = page.evaluate(PROXY_STYLE)
            check(tag + ": #iosFocusProxy 존재 — 화면 안 2px · opacity .001 · 16px · display:none 아님",
                  ps and ps["tag"] == "TEXTAREA" and ps["pos"] == "fixed" and ps["w"] == 2 and ps["h"] == 2
                  and abs(float(ps["op"]) - 0.001) < 0.01 and ps["fs"] == "16px" and ps["vis"] == "visible"
                  and ps["display"] != "none" and ps["inView"] and ps["pe"] == "none"
                  and ps["tabindex"] == "-1" and ps["aria"] == "true", ps)
            check(tag + ": 프록시는 탭·클릭을 가로채지 않음(elementFromPoint)", ps and ps["hitIsSelf"] is False, ps)

            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag)
            check(tag + ": 프록시에 글자가 새지 않음", bool(s) and s["proxyText"] == "", s and s["proxyText"])

            live = page.evaluate(LIVE_STATE)   # 대기 0ms — 타이머 없이도 이미 포커스
            check(tag + ": 클릭 직후(대기 0ms)에도 quickText 포커스 · 시트 뷰포트 안",
                  live["active"] == "quickText" and not live["proxyFocused"]
                  and live["top"] >= 0 and live["bottom"] <= live["vh"] and live["vis"] == "visible", live)

            page.wait_for_timeout(400)
            after = page.evaluate(LIVE_STATE)
            check(tag + ": 다음 프레임 뒤 .instant는 해제(다른 시트 애니메이션 유지)",
                  after["instant"] is False, after)
            check(tag + ": 400ms 뒤에도 quickText 포커스 유지", after["active"] == "quickText", after)

            # 타이핑 → Enter 저장 → 시트 닫힘 + 포커스 정리
            page.keyboard.type("FAB 누르면 키보드가 바로 올라오는지 확인용 메모")
            page.wait_for_timeout(120)
            check(tag + ": 입력한 글이 quickText에 들어감",
                  page.evaluate("() => document.getElementById('quickText').value").startswith("FAB 누르면"), None)
            page.keyboard.press("Enter")
            page.wait_for_timeout(500)
            st = page.evaluate(LIVE_STATE)
            check(tag + ": Enter 저장 후 시트 닫힘", page.evaluate(
                "() => !document.getElementById('quickSheet').classList.contains('open')"), None)
            check(tag + ": 저장 후 포커스가 프록시·입력칸에 남지 않음(키보드 내려감)",
                  st["active"] not in ("iosFocusProxy", "quickText") and not st["proxyFocused"], st)
            check(tag + ": 저장 후 메모 4개(기존 3 + 새 1)", page.locator(".item").count() == 4,
                  page.locator(".item").count())
            check(tag + ": 프록시에 입력이 남지 않음", st["proxyText"] == "", st["proxyText"])

            # 다시 열고 닫기 버튼 — 포커스 정리
            page.click("#fabWrite")
            page.wait_for_timeout(250)
            page.click("#quickClose")
            page.wait_for_timeout(400)
            st = page.evaluate(LIVE_STATE)
            check(tag + ": 닫기 버튼 뒤에도 포커스가 남지 않음",
                  st["active"] not in ("iosFocusProxy", "quickText"), st)

            # 새로고침 뒤 데이터 보존
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(".item", timeout=8000)
            page.wait_for_timeout(300)
            items = page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1') || '{}').items || []")
            check(tag + ": 새로고침 뒤 메모 4개 · 꼬리표·목표 보존",
                  len(items) == 4 and any(i["id"] == "m2" and i.get("pinned") for i in items),
                  [i.get("id") for i in items])
            check(tag + ": 이번 주 한 문장 보존",
                  page.evaluate("""() => {
                      const st = JSON.parse(localStorage.getItem('memo_inbox_v1')||'{}');
                      return !!(st.goals && st.goals.weekly && st.goals.weekly.text);
                  }"""), None)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.screenshot(path=os.path.join(SHOTS, "%s_mobile_sync.png" % engine_name))
            page.close(); ctx.close()

            # ───────── ② iOS visualViewport 시뮬레이션 (보이는 영역 480 · offsetTop 30) ─────────
            vctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                       is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
            vctx.add_init_script(VV_SCRIPT)
            page = vctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            page.goto(BASE, wait_until="domcontentloaded")
            page.wait_for_selector("#feed")
            page.wait_for_timeout(400)
            tag = engine_name + " iOS가시영역480"
            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag, extra="vv")
            check(tag + ": 시트가 키보드 위 가시영역(offsetTop 30 + 높이 480) 안에 있음",
                  bool(s) and s["top"] >= 30 and s["bottom"] <= 30 + 480, s)
            page.wait_for_timeout(400)
            geo = page.evaluate("""() => {
                const ids = ['quickTitle','quickText','quickHint','quickClose','quickSave','quickSaveTop'];
                const out = {};
                for (const id of ids) { const r = document.getElementById(id).getBoundingClientRect();
                    out[id] = [Math.round(r.top), Math.round(r.bottom)]; }
                return {ids: out, vh: window.innerHeight};
            }""")
            ok = all(30 <= v[0] and v[1] <= 510 for v in geo["ids"].values())
            check(tag + ": 헤더·입력칸·힌트·닫기·담기·상단 ✓ 모두 가시영역 안", ok, geo)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.screenshot(path=os.path.join(SHOTS, "%s_ios480_sync.png" % engine_name))
            page.close(); vctx.close()

            # ───────── ③ 데스크톱 1280×800 ─────────
            dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1,
                                       locale="ko-KR", timezone_id="Asia/Seoul")
            page = dctx.new_page()
            page.console_errors = []
            page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page.console_errors.append("pageerror: " + str(e)))
            page.goto(BASE, wait_until="domcontentloaded")
            page.wait_for_selector("#feed")
            page.wait_for_timeout(300)
            tag = engine_name + " 데스크톱1280"
            page.evaluate(SYNC_HOOK)
            page.click("#fabWrite")
            s = page.evaluate("() => window.__sync")
            sync_ok(s, tag)
            check(tag + ": 중앙 모달 — 좌우·위아래 모두 화면 안",
                  bool(s) and s["left"] >= 0 and s["right"] <= s["vw"], s)
            page.wait_for_timeout(350)
            g = page.evaluate("""() => {
                const r = document.getElementById('quickSheet').getBoundingClientRect();
                return {cx: Math.round(r.left + r.width / 2), cy: Math.round(r.top + r.height / 2),
                        w: Math.round(r.width), vw: window.innerWidth, vh: window.innerHeight};
            }""")
            check(tag + ": 가로 560px·화면 정중앙", g["w"] == 560 and abs(g["cx"] - g["vw"] // 2) <= 2
                  and abs(g["cy"] - g["vh"] // 2) <= 2, g)
            # 데스크톱에서도 프록시 경유 포커스가 글자를 삼키지 않는지
            page.keyboard.type("데스크톱 동기 오픈 확인")
            page.wait_for_timeout(150)
            check(tag + ": 입력이 quickText로 들어감",
                  page.evaluate("() => document.getElementById('quickText').value") == "데스크톱 동기 오픈 확인", None)
            errs = [e for e in page.console_errors if "favicon" not in e and "ERR_" not in e
                    and "Failed to load resource" not in e]
            check(tag + ": 콘솔 에러 0건", len(errs) == 0, errs[:3])
            page.close(); dctx.close()
            browser.close()

        total = len(results)
    passed = sum(1 for _, ok_, _ in results if ok_)
    print("\n=== %d/%d 통과 ===" % (passed, total))
    if passed != total:
        print("실패:")
        for name, ok_, detail in results:
            if not ok_:
                print(" -", name, "|", detail[:400])
    return passed == total


if __name__ == "__main__":
    ok = run()
    raise SystemExit(0 if ok else 1)
