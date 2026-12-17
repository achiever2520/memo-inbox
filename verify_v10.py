"""성취자 인박스 v10 — 필기체 브랜드 · 이번 주 한 문장 · Now or Never · 9단계 목표 · 체크박스 · 자동 번호 검증.

확인하는 것
- 브랜드: 제목·헤더가 `성취자 인박스`, 필기체(InboxBrush) 실제 로드, 모바일 헤더 안 깨짐
- 이번 주 한 문장: 입력·수정·지우기·새로고침 유지, 저장소 goals.weekly
- 🎯 목표: 9단계 + 최근 1년 실행 항목(상태·진행률·메모) 저장/유지/삭제, 메모는 건드리지 않음
- `[` 한 글자 → 즉시 ☐ (줄 첫머리만), 카드에서 눌러 ☐↔☑ + upd 갱신, 고치기 시트 체크 항목
- `1. ` + Enter → `2. ` 자동 번호, 번호만 남으면 Enter로 빠져나오기
- 3일(72시간) 지난 내일·일주일 메모 → NOW OR NEVER 슬림 배너(팝업 아님), 눌러서 열기·완료
- 미분류 UI 없음(칩·배지·토스트 문구)
- v9 데이터(별·시점·사진·고정·꼬리표) 보존 + 기기 두 대에서 목표·체크박스 병합
- 모바일·데스크톱 가로 넘침 0, 미니앱 빌드본 동일 동작

실행:
  LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
    python3 projects/memo-inbox/verify_v10.py

  라이브: MEMO_BASE="https://achiever2520.github.io/memo-inbox/" python3 projects/memo-inbox/verify_v10.py
"""
import http.server
import json
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MINIAPP_DIR = os.path.join(ROOT, "mini-apps", "memo-inbox")
PORT = 8811
MINI_PORT = 8812
BASE = os.environ.get("MEMO_BASE", "")
SECTIONS = os.environ.get("MEMO_SECTIONS", "")
OUT = "/workspace/downloads"
SHOTS = "/workspace/browser/v10"
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

results = []
H = 3600 * 1000


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def want(section):
    if not SECTIONS:
        return True
    return section in SECTIONS.split(",")


def serve(directory, port):
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=directory, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def url():
    return BASE or f"http://127.0.0.1:{PORT}/index.html"


def shot(page, name):
    path = os.path.join(OUT, name)
    page.screenshot(path=path)
    return path


# ─────────────────────────── 시드 ───────────────────────────
def legacy_state():
    """v9까지 쓰던 모양 그대로 — star·horizon·images·pinned·done·rules. goals 키는 없다."""
    now = int(time.time() * 1000)
    items = [
        {"id": "old1", "text": "예전에 쓴 메모 — 릴스 후킹 문장 고치기", "tags": ["콘텐츠소재"],
         "created": now - 30 * H, "upd": now - 30 * H, "done": False, "pinned": False, "star": True},
        {"id": "old2", "text": "예전 할일 메모 / 환불 문의 전화하기", "tags": ["할일"],
         "created": now - 40 * H, "upd": now - 40 * H, "done": False, "pinned": True, "horizon": "week"},
        {"id": "old3", "text": "예전 깨달음 — 결국 본질을 반복하는 사람이 이긴다", "tags": ["깨달음"],
         "created": now - 50 * H, "upd": now - 50 * H, "done": True, "pinned": False},
        {"id": "old4", "text": "사진 붙인 예전 메모", "tags": ["쇼핑·생활"],
         "created": now - 60 * H, "upd": now - 60 * H, "done": False, "pinned": False,
         "images": ["data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="]},
    ]
    return {"v": 1, "updatedAt": now - 60 * H, "items": items, "deleted": {},
            "rules": [{"key": "할일", "color": "#2E7DF7", "bg": "#E7F0FE", "todo": True, "kw": {"해야": 2}},
                      {"key": "깨달음", "color": "#6C5CE7", "bg": "#EFECFF", "kw": {"깨달": 3}}],
            "rulesUpdatedAt": 1000}


def now_state():
    """Now or Never 판정용 — 72시간 경계만 다르게 둔 메모들."""
    now = int(time.time() * 1000)
    mk = lambda i, txt, h, horizon, done=False: {
        "id": i, "text": txt, "tags": ["할일"], "created": now - h * H, "upd": now - h * H,
        "done": done, "pinned": False, "horizon": horizon}
    return {"v": 1, "updatedAt": now, "items": [
        mk("late1", "미스터카츠 이중결제 환불 문의 전화하기", 96, "tomorrow"),
        mk("late2", "릴스 후킹 첫 문장 다시 써보기", 80, "week"),
        mk("month", "한 달 뒤 볼 세일즈 퍼널 정리", 96, "month"),
        mk("fresh", "어제 만든 내일 메모", 20, "tomorrow"),
        mk("done1", "이미 끝낸 내일 메모", 96, "tomorrow", True),
        mk("nohz", "시점 없는 예전 메모", 96, None),
    ], "deleted": {}}


OVERFLOW_JS = """() => {
  const de = document.documentElement, b = document.body;
  const vw = window.innerWidth;
  const bad = [];
  document.querySelectorAll('*').forEach(el => {
    const r = el.getBoundingClientRect();
    if (!r.width && !r.height) return;
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed') return;
    if (r.right > vw + 1 || r.left < -1) {
      let anc = el.parentElement, inScroller = false;
      while (anc) {
        const acs = getComputedStyle(anc);
        if (anc.classList && (anc.classList.contains('filters') || anc.classList.contains('sheet') ||
            anc.classList.contains('copybox') || anc.classList.contains('hzseg'))) inScroller = true;
        anc = anc.parentElement;
      }
      if (!inScroller) bad.push(el.tagName + '.' + (el.className || ''));
    }
  });
  window.scrollTo(400, 0);
  const sx = window.scrollX;
  window.scrollTo(0, 0);
  return {vw, docSW: de.scrollWidth, bodySW: b.scrollWidth, sx, bad: bad.slice(0, 6), badCount: bad.length};
}"""


def no_overflow(page, label):
    r = page.evaluate(OVERFLOW_JS)
    ok = r["docSW"] <= r["vw"] and r["sx"] == 0 and r["badCount"] == 0
    check(f"{label}: 가로 넘침 없음", ok, r)
    return ok


def mobile_ctx(browser, w=390, h=844):
    return browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                               is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")


def open_page(ctx, errors, seed=None, wait=700):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    if seed is not None:
        page.add_init_script(
            "if (!localStorage.getItem('memo_inbox_v1')) localStorage.setItem('memo_inbox_v1', %s)"
            % json.dumps(json.dumps(seed)))
    page.goto(url(), wait_until="load")
    page.wait_for_timeout(wait)
    return page


def store(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1') || '{}')")


def items(page):
    return store(page).get("items") or []


def goals(page):
    return store(page).get("goals") or {}


def err_check(errors, label):
    real = [e for e in errors if "favicon" not in e and "Failed to load resource" not in e]
    check(f"{label}: 콘솔·페이지 오류 0", not real, real[:3])


# ══════════════════════ 1. 브랜드 ══════════════════════
def brand_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs)
    check("모바일: 제목이 '성취자 인박스'", p.title().startswith("성취자 인박스"), p.title())
    check("모바일: 헤더 로고 글자", p.inner_text(".brand h1").strip() == "성취자 인박스", p.inner_text(".brand h1"))
    ff = p.eval_on_selector(".brand h1", "e => getComputedStyle(e).fontFamily")
    check("모바일: 로고에 필기체 폰트 적용", "InboxBrush" in ff, ff)
    loaded = p.evaluate("() => document.fonts ? document.fonts.check('16px InboxBrush') : null")
    check("모바일: 필기체 폰트 실제 로드(외부 요청 없음)", loaded is True, loaded)
    hh = p.evaluate("() => document.querySelector('.top').getBoundingClientRect().height")
    check("모바일: 헤더 높이 90px 이하(깨지지 않음)", hh <= 90, hh)
    btn = p.evaluate("""() => {
      const b = document.getElementById('goalBtn'); const r = b.getBoundingClientRect();
      return {w: r.width, h: r.height, label: getComputedStyle(b.querySelector('.gl')).display};
    }""")
    check("모바일: 🎯 목표 버튼 있음(아이콘만)", btn["w"] >= 30 and btn["w"] <= 44 and btn["label"] == "none", btn)
    check("모바일: 검색·도움말 버튼 그대로", p.eval_on_selector_all(".top #searchBtn, .top #helpBtn", "e => e.length") == 2)
    no_overflow(p, "모바일 헤더")
    shot(p, "v10_mobile_top.png")
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs)
    gl = p.eval_on_selector("#goalBtn .gl", "e => [getComputedStyle(e).display, e.textContent]")
    check("데스크톱: 🎯 목표 글자까지 보임", gl[0] != "none" and gl[1] == "목표", gl)
    no_overflow(p, "데스크톱 헤더")
    check("데스크톱: manifest 이름이 성취자 인박스", p.evaluate(
        "() => fetch('manifest.json').then(r => r.json()).then(m => m.short_name)") == "성취자 인박스")
    err_check(errs, "브랜드")
    ctx.close()


# ══════════════════════ 2. 이번 주 한 문장 ══════════════════════
def week_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs)
    check("한 문장: 처음엔 안내 문구", "이번 주 꼭 기억할 한 문장" in p.inner_text("#weekText"), p.inner_text("#weekText"))
    check("한 문장: 배너는 얇다(높이 60px 이하)",
          p.evaluate("() => document.getElementById('weekBar').getBoundingClientRect().height") <= 60,
          p.evaluate("() => document.getElementById('weekBar').getBoundingClientRect().height"))
    p.click("#weekView")
    p.wait_for_timeout(250)
    check("한 문장: 누르면 그 자리에서 입력", p.evaluate("() => !document.getElementById('weekForm').hidden"))
    p.fill("#weekInput", "매주 7%씩만 앞으로 간다")
    p.keyboard.press("Enter")
    p.wait_for_timeout(350)
    check("한 문장: Enter로 고정", p.inner_text("#weekText") == "매주 7%씩만 앞으로 간다", p.inner_text("#weekText"))
    check("한 문장: 저장소 goals.weekly.text", goals(p).get("weekly", {}).get("text") == "매주 7%씩만 앞으로 간다",
          goals(p).get("weekly"))
    check("한 문장: 고정 시각 기록", (goals(p).get("weekly", {}) or {}).get("at", 0) > 0)
    check("한 문장: 메모는 그대로 0개", len(items(p)) == 0, len(items(p)))
    p.reload(wait_until="load")
    p.wait_for_timeout(500)
    check("한 문장: 새로고침해도 그대로", p.inner_text("#weekText") == "매주 7%씩만 앞으로 간다", p.inner_text("#weekText"))
    p.click("#weekView")
    p.wait_for_timeout(250)
    check("한 문장: 다시 누르면 지금 문장이 들어 있음", p.input_value("#weekInput") == "매주 7%씩만 앞으로 간다")
    p.fill("#weekInput", "이번 주는 결제 붙이는 데만 집중")
    p.keyboard.press("Escape")
    p.wait_for_timeout(250)
    check("한 문장: Esc는 저장하지 않고 닫음", p.inner_text("#weekText") == "매주 7%씩만 앞으로 간다", p.inner_text("#weekText"))
    p.click("#weekView")
    p.wait_for_timeout(200)
    p.fill("#weekInput", "바깥을 눌러도 저장")
    p.click(".brand h1")
    p.wait_for_timeout(350)
    check("한 문장: 바깥을 눌러도 저장된다", p.inner_text("#weekText") == "바깥을 눌러도 저장", p.inner_text("#weekText"))
    p.click("#weekView")
    p.wait_for_timeout(200)
    p.click("#weekClear")
    p.wait_for_timeout(350)
    check("한 문장: ✕로 지우면 안내 문구로", "적어두세요" in p.inner_text("#weekText"), p.inner_text("#weekText"))
    check("한 문장: 지운 것도 저장소에 반영", goals(p).get("weekly", {}).get("text") == "", goals(p).get("weekly"))
    no_overflow(p, "한 문장")
    err_check(errs, "한 문장")
    ctx.close()


# ══════════════════════ 3. 목표 ══════════════════════
def goals_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=legacy_state())
    before = len(items(p))
    p.click("#goalBtn")
    p.wait_for_timeout(400)
    check("목표: 시트 열림", p.evaluate("() => document.getElementById('goalSheet').classList.contains('open')"))
    check("목표: 9단계 칸", p.eval_on_selector_all("#goalSteps .gstep", "e => e.length") == 9,
          p.eval_on_selector_all("#goalSteps .gstep", "e => e.length"))
    check("목표: 처음엔 실행 항목 없음 안내", "실행 항목이 없어요" in p.inner_text("#goalYear"), p.inner_text("#goalYear")[:40])
    shot(p, "v10_mobile_goals_empty.png")
    steps = ["컴과 3학년 마무리", "SNS 1:1 코칭 10명", "훅팟 베타", "에스플립 B2B 3곳",
             "월 1,000만원", "전자책 5,000부", "인천프 2기", "플랫폼 출시", "회사 설립"]
    for i, s in enumerate(steps):
        p.fill(f'#goalSteps .gstep[data-i="{i}"]', s)
    p.click("#goalAddYear")
    p.wait_for_timeout(250)
    p.fill('#goalYear .yr-title[data-i="0"]', "훅팟 유료 사용자 1,000명")
    p.click('#goalYear .yr-st[data-st="doing"][data-i="0"]')
    p.wait_for_timeout(200)
    p.eval_on_selector('#goalYear [data-rng="0"]', """el => {
      el.value = 40;
      el.dispatchEvent(new Event('input', {bubbles: true}));
      el.dispatchEvent(new Event('change', {bubbles: true}));
    }""")
    p.fill("#goalYear .yr-memo", "랜딩 완성, 결제 붙이는 중")
    check("목표: 진행률 표시가 따라옴", p.eval_on_selector("#yrPct0", "e => e.textContent") == "40%",
          p.eval_on_selector("#yrPct0", "e => e.textContent"))
    shot(p, "v10_mobile_goals_filled.png")
    p.click("#goalSave")
    p.wait_for_timeout(400)
    g = goals(p)
    check("목표: 시트 저장 후 닫힘", not p.evaluate("() => document.getElementById('goalSheet').classList.contains('open')"))
    check("목표: 9단계 저장", g.get("steps") == steps, g.get("steps"))
    check("목표: 실행 항목 저장", len(g.get("year") or []) == 1, g.get("year"))
    yr = (g.get("year") or [{}])[0]
    check("목표: 상태·진행률·메모 저장",
          yr.get("status") == "doing" and yr.get("progress") == 40 and yr.get("memo") == "랜딩 완성, 결제 붙이는 중", yr)
    check("목표: 메모 데이터는 그대로", len(items(p)) == before, (before, len(items(p))))
    check("목표: 예전 메모 별·시점 보존",
          any(i.get("star") for i in items(p)) and any(i.get("horizon") == "week" for i in items(p)))
    p.reload(wait_until="load")
    p.wait_for_timeout(500)
    p.click("#goalBtn")
    p.wait_for_timeout(400)
    check("목표: 새로고침 뒤에도 9단계", p.eval_on_selector_all("#goalSteps .gstep", "els => els.map(e => e.value)")[:3] == steps[:3],
          p.eval_on_selector_all("#goalSteps .gstep", "els => els.map(e => e.value)")[:3])
    check("목표: 새로고침 뒤에도 진행률·메모",
          p.eval_on_selector("#yrPct0", "e => e.textContent") == "40%" and "결제" in p.eval_on_selector(".yr-memo", "e => e.value"))
    # 두 번째 항목 + 완료 상태 → 진행률 100
    p.click("#goalAddYear")
    p.wait_for_timeout(250)
    p.fill('#goalYear .yr-title[data-i="1"]', "전자책 5,000부 판매")
    p.click('#goalYear .yr-st[data-st="done"][data-i="1"]')
    p.wait_for_timeout(200)
    check("목표: 완료를 고르면 진행률 100%", p.eval_on_selector("#yrPct1", "e => e.textContent") == "100%",
          p.eval_on_selector("#yrPct1", "e => e.textContent"))
    p.click("#goalSave")
    p.wait_for_timeout(350)
    check("목표: 두 항목 저장", len(goals(p).get("year") or []) == 2, len(goals(p).get("year") or []))
    # 삭제
    p.click("#goalBtn")
    p.wait_for_timeout(350)
    p.click('#goalYear .yr-del[data-del="1"]')
    p.wait_for_timeout(250)
    check("목표: 항목 지우면 화면에서 사라짐", p.eval_on_selector_all("#goalYear .yearrow", "e => e.length") == 1)
    p.click("#goalSave")
    p.wait_for_timeout(350)
    check("목표: 지운 항목이 저장에도 반영", len(goals(p).get("year") or []) == 1, goals(p).get("year"))
    check("목표: 9단계는 지워지지 않음", goals(p).get("steps") == steps)
    # 닫기만 하면 반영 안 됨
    p.click("#goalBtn")
    p.wait_for_timeout(300)
    p.fill('#goalSteps .gstep[data-i="0"]', "닫기만 하면 사라져야 함")
    p.click("#goalClose")
    p.wait_for_timeout(300)
    check("목표: 닫기만 하면 저장 안 됨", goals(p).get("steps")[0] == steps[0], goals(p).get("steps")[0])
    no_overflow(p, "목표")
    err_check(errs, "목표")
    ctx.close()

    # 데스크톱 중앙 모달
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs)
    p.click("#goalBtn")
    p.wait_for_timeout(400)
    box = p.evaluate("""() => {
      const s = document.getElementById('goalSheet').getBoundingClientRect();
      return {w: Math.round(s.width), cx: Math.round(s.left + s.width / 2), cy: Math.round(s.top + s.height / 2)};
    }""")
    check("목표(데스크톱): 560px 중앙 카드", box["w"] == 560 and box["cx"] == 720 and box["cy"] == 450, box)
    shot(p, "v10_desktop_goals.png")
    err_check(errs, "목표(데스크톱)")
    ctx.close()


# ══════════════════════ 4. 체크박스 ══════════════════════
def check_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=legacy_state())

    p.click("#input")
    p.type("#input", "[", delay=50)
    p.wait_for_timeout(150)
    check("체크박스: '[' 한 글자로 즉시 ☐", p.input_value("#input") == "☐ ", repr(p.input_value("#input")))
    check("체크박스: 커서가 ☐ 뒤로", p.evaluate("() => document.getElementById('input').selectionStart") == 2)
    p.keyboard.press("]")
    p.wait_for_timeout(120)
    check("체크박스: 습관처럼 누른 ']'는 먹지 않음", p.input_value("#input") == "☐ ", repr(p.input_value("#input")))
    p.type("#input", "우유 사기", delay=25)
    p.keyboard.press("Shift+Enter")
    p.type("#input", "[", delay=50)
    p.type("#input", "세제 사기", delay=25)
    p.wait_for_timeout(150)
    p.keyboard.press("Enter")
    p.wait_for_timeout(420)
    saved = items(p)[0]
    check("체크박스: 저장된 본문에 ☐ 두 줄", saved["text"] == "☐ 우유 사기\n☐ 세제 사기", repr(saved["text"]))
    check("체크박스: 카드에 누를 수 있는 체크박스 2개",
          p.eval_on_selector_all(".item .chkline", "e => e.length") == 2,
          p.eval_on_selector_all(".item .chkline", "e => e.length"))
    check("체크박스: 처음엔 미체크", p.get_attribute(".item .chkline", "aria-pressed") == "false")
    upd0 = items(p)[0]["upd"]
    p.wait_for_timeout(5)
    p.click(".item .chkline")
    p.wait_for_timeout(350)
    after = items(p)[0]
    check("체크박스: 눌러서 ☑로 토글", after["text"] == "☑ 우유 사기\n☐ 세제 사기", repr(after["text"]))
    check("체크박스: 토글할 때 upd 갱신(동기화 대상)", after["upd"] > upd0, f"{upd0} → {after['upd']}")
    check("체크박스: aria-pressed=true", p.get_attribute(".item .chkline", "aria-pressed") == "true")
    check("체크박스: 카드가 고치기 시트로 열리지 않음",
          not p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))
    check("체크박스: 끝낸 줄은 취소선", p.eval_on_selector(".item .chkline .clbl", "e => getComputedStyle(e).textDecorationLine") != "none",
          p.eval_on_selector(".item .chkline .clbl", "e => getComputedStyle(e).textDecorationLine"))
    p.click(".item .chkline")
    p.wait_for_timeout(320)
    check("체크박스: 다시 누르면 ☐로 돌아옴", items(p)[0]["text"].startswith("☐ 우유"), repr(items(p)[0]["text"]))
    shot(p, "v10_mobile_checks.png")

    # 줄 가운데 '['는 체크박스가 아니다
    p.click("#input")
    p.type("#input", "메모 [참고] 로 남기기", delay=20)
    p.wait_for_timeout(150)
    check("체크박스: 줄 가운데 '['는 그대로", p.input_value("#input") == "메모 [참고] 로 남기기", repr(p.input_value("#input")))
    p.fill("#input", "")
    p.wait_for_timeout(80)

    # 고치기 시트
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('우유'));
      art.querySelector('.more').click();
    }""")
    p.wait_for_timeout(450)
    check("체크박스: 시트에 체크 항목 보임", p.evaluate("() => !document.getElementById('editChecks').hidden"))
    check("체크박스: 시트 체크 항목 2개", p.eval_on_selector_all("#editChecks .chkline", "e => e.length") == 2,
          p.eval_on_selector_all("#editChecks .chkline", "e => e.length"))
    p.click("#editChecks .chkline")
    p.wait_for_timeout(250)
    check("체크박스: 시트에서 누르면 본문도 바뀜", "☑" in p.input_value("#editText"), repr(p.input_value("#editText")))
    p.click("#editSave")
    p.wait_for_timeout(400)
    check("체크박스: 저장하면 메모에 반영", "☑" in items(p)[0]["text"], repr(items(p)[0]["text"]))

    # 예전 메모 보존 + 체크박스 추가해도 나머지 그대로
    ids = [i["id"] for i in items(p)]
    check("체크박스: 예전 메모 4개 그대로 남아 있음",
          all(k in ids for k in ("old1", "old2", "old3", "old4")) and len(ids) == 5, ids)
    no_overflow(p, "체크박스")
    err_check(errs, "체크박스")
    ctx.close()


# ══════════════════════ 5. 자동 번호 ══════════════════════
def number_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs)
    p.click("#input")
    p.type("#input", "1. 첫째 항목", delay=20)
    p.keyboard.press("Enter")
    p.wait_for_timeout(150)
    check("번호: Enter로 '2. ' 자동", p.input_value("#input") == "1. 첫째 항목\n2. ", repr(p.input_value("#input")))
    check("번호: 아직 저장되지 않음(줄바꿈만)", len(items(p)) == 0, len(items(p)))
    p.type("#input", "둘째 항목", delay=20)
    p.keyboard.press("Enter")
    p.wait_for_timeout(150)
    check("번호: '3. '로 이어짐", p.input_value("#input").endswith("\n3. "), repr(p.input_value("#input")))
    p.keyboard.press("Enter")   # 번호만 있는 줄 → 번호 지우고 빠져나옴
    p.wait_for_timeout(150)
    check("번호: 빈 번호에서 Enter → 번호 지움", p.input_value("#input") == "1. 첫째 항목\n2. 둘째 항목\n", repr(p.input_value("#input")))
    p.keyboard.press("Enter")   # 일반 줄 → 저장
    p.wait_for_timeout(420)
    check("번호: 일반 줄 Enter로 저장", len(items(p)) == 1, len(items(p)))
    check("번호: 저장된 본문", items(p)[0]["text"] == "1. 첫째 항목\n2. 둘째 항목", repr(items(p)[0]["text"]))
    check("번호: 번호 줄은 체크박스가 아님", p.eval_on_selector_all(".item .chkline", "e => e.length") == 0)
    check("번호: 본문에 번호 그대로 보임", "1. 첫째 항목" in p.inner_text("#feed"), p.inner_text("#feed")[:60])
    # 고치기 시트에서도
    p.click(".item .txt")
    p.wait_for_timeout(400)
    ta = "#editText"
    p.eval_on_selector(ta, """el => { el.focus(); el.setSelectionRange(el.value.length, el.value.length); }""")
    p.keyboard.press("Enter")
    p.wait_for_timeout(150)
    check("번호: 고치기에서도 '3. ' 자동", p.input_value(ta).endswith("\n3. "), repr(p.input_value(ta)))
    err_check(errs, "번호")
    ctx.close()


# ══════════════════════ 6. Now or Never ══════════════════════
def now_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=now_state())
    check("Now or Never: 배너 보임", not p.evaluate("() => document.getElementById('nowBar').hidden"))
    txt = p.inner_text("#nowBar")
    check("Now or Never: 슬로건 표기", "NOW OR NEVER" in txt, txt.replace("\n", " | "))
    check("Now or Never: 3일 지난 2건만", p.inner_text(".now-n") == "2", p.inner_text(".now-n"))
    check("Now or Never: 대표 메모 미리보기", "미스터카츠" in txt, txt.replace("\n", " | "))
    check("Now or Never: 팝업으로 가로막지 않음",
          not p.evaluate("() => document.getElementById('scrim').classList.contains('open')")
          and not p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))
    no_overflow(p, "Now or Never")
    shot(p, "v10_mobile_now.png")
    p.click(".now-main")
    p.wait_for_timeout(450)
    check("Now or Never: 누르면 그 메모가 열림",
          p.evaluate("() => document.getElementById('editSheet').classList.contains('open')")
          and "미스터카츠" in p.input_value("#editText"), p.input_value("#editText")[:30])
    p.click("#editCancel")
    p.wait_for_timeout(350)
    p.click(".now-done")
    p.wait_for_timeout(450)
    check("Now or Never: ✓로 바로 완료", [i for i in items(p) if i["id"] == "late1"][0]["done"] is True)
    check("Now or Never: 하나 끝내면 1건", p.inner_text(".now-n") == "1", p.inner_text(".now-n"))
    check("Now or Never: 다음 메모로 미리보기 바뀜", "릴스 후킹" in p.inner_text("#nowBar"), p.inner_text("#nowBar").replace("\n", " | "))
    p.click(".now-done")
    p.wait_for_timeout(400)
    check("Now or Never: 다 끝내면 배너 숨김", p.evaluate("() => document.getElementById('nowBar').hidden"))
    p.reload(wait_until="load")
    p.wait_for_timeout(500)
    check("Now or Never: 새로고침해도 안 뜸", p.evaluate("() => document.getElementById('nowBar').hidden"))

    # 71시간이면 안 뜬다
    ctx2 = mobile_ctx(browser)
    st = now_state()
    st["items"] = [dict(st["items"][3])]
    st["items"][0]["created"] = st["items"][0]["upd"] = int(time.time() * 1000) - 71 * H
    p2 = open_page(ctx2, errs, seed=st)
    check("Now or Never: 71시간은 아직 안 뜸", p2.evaluate("() => document.getElementById('nowBar').hidden"))
    ctx2.close()
    err_check(errs, "Now or Never")
    ctx.close()


# ══════════════════════ 7. 미분류 제거 ══════════════════════
def noclass_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=legacy_state())
    body = p.inner_text("body")
    check("미분류: 화면 어디에도 '미분류' 없음", "미분류" not in body)
    chips = p.inner_text("#filters") + p.inner_text("#hfilter")
    check("미분류: 필터 칩에도 없음", "미분류" not in chips, chips.replace("\n", " | ")[:80])
    check("미분류: '미분류 정리' 칩 없음", p.eval_on_selector_all("[data-review]", "e => e.length") == 0)
    p.click("#input")
    p.type("#input", "아무 꼬리표도 안 붙는 짧은 낱말", delay=15)
    p.keyboard.press("Enter")
    p.wait_for_timeout(420)
    toast = p.inner_text("#toast")
    check("미분류: 저장 토스트에 '분류 없음' 없음", "분류 없음" not in toast and "담았어요" in toast, toast)
    untagged = [i for i in items(p) if "꼬리표도" in i["text"]]
    check("미분류: 꼬리표 없는 메모도 저장·표시", len(untagged) == 1 and "꼬리표도" in p.inner_text("#feed"))
    p.reload(wait_until="load")
    p.wait_for_timeout(500)
    check("미분류: 새로고침해도 그대로 조회", "꼬리표도" in p.inner_text("#feed"))
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('꼬리표도'));
      art.querySelector('.more').click();
    }""")
    p.wait_for_timeout(450)
    check("미분류: 편집도 그대로", "꼬리표도" in p.input_value("#editText"), p.input_value("#editText"))
    err_check(errs, "미분류")
    ctx.close()


# ══════════════════════ 8. v9 데이터 보존 · 기기 두 대 동기화 ══════════════════════
MOCK_JS = r"""
(function(){
  var STALE = __STALE_META__;
  function mkUser(meta){ return { id:"u1", email:"test@memo.test", user_metadata: Object.assign({}, meta||{}) }; }
  var auth = {
    getSession: function(){ return Promise.resolve({ data:{ session:{ access_token:"t", user: mkUser(STALE) } }, error:null }); },
    onAuthStateChange: function(){ return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){ return window.__readServer().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; }); },
    updateUser: function(payload){
      return window.__mergeMeta((payload && payload.data) || {}).then(function(){ return window.__readServer(); })
        .then(function(st){ STALE = st.meta; return { data:{ user: mkUser(st.meta) }, error:null }; });
    },
    signOut: function(){ return Promise.resolve({ error:null }); },
    signInWithPassword: function(){ return Promise.resolve({ data:{ user:mkUser({}), session:{ user:mkUser({}) } }, error:null }); },
    signUp: function(){ return Promise.resolve({ data:{ user:mkUser({}), session:{ user:mkUser({}) } }, error:null }); },
    signInWithOAuth: function(){ return Promise.resolve({ data:{ url:"about:blank" }, error:null }); }
  };
  function tableApi(){
    var q = {
      eq: function(){ return q; },
      maybeSingle: function(){
        return window.__readTable().then(function(st){ return { data: st ? { state: st } : null, error:null }; });
      },
      then: function(res, rej){ return q.maybeSingle().then(res, rej); }
    };
    return {
      select: function(){ return q; },
      upsert: function(row){ return window.__writeTable(row.state).then(function(){ return { error:null }; }); }
    };
  }
  window.supabase = { createClient: function(){ return { auth: auth, from: function(){ return tableApi(); } }; } };
})();
"""

srv = {"meta": {}, "table": {}}


def reset_server():
    srv["meta"] = {}
    srv["table"] = {}


def read_server():
    return json.loads(json.dumps(srv))


def merge_meta(d):
    m = srv["meta"] or {}
    for k, v in (d or {}).items():
        m[k] = v
    srv["meta"] = m
    return True


def read_table():
    return json.loads(json.dumps(srv["table"].get("u1")))


def write_table(st):
    srv["table"]["u1"] = json.loads(json.dumps(st))
    return True


def new_device(browser, seed=None, errors=None, width=1180):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    if errors is not None:
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.expose_binding("__readServer", lambda source: read_server())
    page.expose_binding("__mergeMeta", lambda source, d=None: merge_meta(d))
    page.expose_binding("__readTable", lambda source: read_table())
    page.expose_binding("__writeTable", lambda source, st=None: write_table(st))
    page.add_init_script(MOCK_JS.replace("__STALE_META__", json.dumps({})))
    if seed is not None:
        page.add_init_script("localStorage.setItem('memo_inbox_v1', %s)" % json.dumps(json.dumps(seed)))
    page.goto(url(), wait_until="load")
    page.wait_for_timeout(900)
    return page


def sync_section(browser):
    errs = []
    reset_server()
    A = new_device(browser, seed=legacy_state(), errors=errs)
    check("동기화: 기기 A 로그인 상태 표시", not A.evaluate("() => document.getElementById('syncPill').hidden"))
    check("동기화: A의 예전 메모 4개", len(items(A)) == 4, len(items(A)))
    check("동기화: 예전 스냅샷에 goals가 없어도 살아남음", goals(A) is not None)
    # A에서 한 문장 + 목표 단계
    A.click("#weekView")
    A.wait_for_timeout(250)
    A.fill("#weekInput", "폰에서 적은 이번 주 한 문장")
    A.keyboard.press("Enter")
    A.wait_for_timeout(300)
    A.click("#goalBtn")
    A.wait_for_timeout(350)
    A.fill('#goalSteps .gstep[data-i="0"]', "폰에서 적은 1단계")
    A.click("#goalSave")
    A.wait_for_timeout(1200)

    B = new_device(browser, errors=errs)
    B.wait_for_timeout(600)
    gB = goals(B)
    check("동기화: 노트북이 한 문장을 받아옴", gB.get("weekly", {}).get("text") == "폰에서 적은 이번 주 한 문장", gB.get("weekly"))
    check("동기화: 노트북이 9단계 목표를 받아옴", (gB.get("steps") or [""])[0] == "폰에서 적은 1단계", gB.get("steps", [])[:2])
    check("동기화: 노트북에도 예전 메모 4개", len(items(B)) == 4, len(items(B)))
    check("동기화: 노트북 화면에 한 문장 보임", "폰에서 적은 이번 주" in B.inner_text("#weekText"), B.inner_text("#weekText"))

    # B에서 1년 항목 추가 + 체크박스 토글
    B.click("#goalBtn")
    B.wait_for_timeout(350)
    B.click("#goalAddYear")
    B.wait_for_timeout(250)
    B.fill('#goalYear .yr-title[data-i="0"]', "노트북에서 적은 실행 항목")
    B.click("#goalSave")
    B.wait_for_timeout(1200)
    B.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('예전 할일'));
      art.querySelector('.more').click();
    }""")
    B.wait_for_timeout(400)
    B.eval_on_selector("#editText", """el => {
      el.value = el.value + '\\n☐ 노트북에서 추가한 체크';
      el.dispatchEvent(new Event('input', {bubbles:true}));
    }""")
    B.click("#editSave")
    B.wait_for_timeout(1300)

    A.click("#syncPill")
    A.wait_for_timeout(1600)
    gA = goals(A)
    check("동기화: 폰이 1년 항목을 받아옴",
          any(r.get("title") == "노트북에서 적은 실행 항목" for r in (gA.get("year") or [])), gA.get("year"))
    check("동기화: 폰에서 한 문장이 지워지지 않음", gA.get("weekly", {}).get("text") == "폰에서 적은 이번 주 한 문장", gA.get("weekly"))
    check("동기화: 폰에서 9단계가 지워지지 않음", (gA.get("steps") or [""])[0] == "폰에서 적은 1단계", gA.get("steps", [])[:2])
    old2 = [i for i in items(A) if i["id"] == "old2"]
    check("동기화: 다른 기기에서 넣은 체크박스가 폰에 내려옴",
          old2 and "☐ 노트북에서 추가한 체크" in old2[0]["text"], old2[0]["text"][:50] if old2 else None)
    check("동기화: 메모 개수 그대로 4개", len(items(A)) == 4, len(items(A)))
    check("동기화: 별·사진·고정 그대로",
          any(i.get("star") for i in items(A)) and any(i.get("images") for i in items(A)) and any(i.get("pinned") for i in items(A)))
    check("동기화: 서버(테이블)에도 goals 저장됨", bool((read_table() or {}).get("goals")), bool((read_table() or {}).get("goals")))
    check("동기화: user_metadata에는 쓰지 않음", "memo_inbox_items" not in (srv["meta"] or {}), list((srv["meta"] or {}).keys()))
    err_check(errs, "동기화")
    # 스크린샷용
    A.screenshot(path=os.path.join(OUT, "v10_desktop.png"))


# ══════════════════════ 9. 레이아웃 · 스크린샷 ══════════════════════
def layout_section(browser):
    errs = []
    for w, h, name in [(360, 800, "v10_mobile_360.png"), (390, 844, "v10_mobile.png"), (414, 896, "v10_mobile_414.png"),
                       (1280, 800, "v10_macbook.png"), (1440, 900, "v10_desktop_full.png")]:
        ctx = mobile_ctx(browser, w, h) if w < 720 else browser.new_context(
            viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul")
        st = now_state()
        st["items"] += legacy_state()["items"]
        st["goals"] = {"weekly": {"text": "매주 7%씩만 앞으로 간다", "at": 1},
                       "steps": [f"{i+1}단계" for i in range(9)], "stepsAt": 1,
                       "year": [{"id": "y1", "title": "훅팟 유료 사용자 1,000명", "status": "doing",
                                 "progress": 40, "memo": "결제 붙이는 중", "at": 1}],
                       "yearAt": 1, "updatedAt": 1}
        p = open_page(ctx, errs, seed=st)
        no_overflow(p, f"{w}px")
        check(f"{w}px: 배너가 서로 겹치지 않음",
              p.evaluate("""() => {
                const a = document.getElementById('weekBar').getBoundingClientRect();
                const b = document.getElementById('nowBar').getBoundingClientRect();
                const c = document.querySelector('.composer').getBoundingClientRect();
                return b.top >= a.bottom - 1 && c.top >= b.bottom - 1;
              }"""))
        shot(p, name)
        ctx.close()
    # 로그인한 상태의 모바일 헤더(☁️ + 이름)에서도 안 넘침
    reset_server()
    p = new_device(browser, seed=legacy_state(), errors=errs, width=390)
    p.wait_for_timeout(400)
    check("390px: 로그인 상태에서도 헤더 넘침 없음",
          p.evaluate("() => document.documentElement.scrollWidth") <= 390,
          p.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
    check("390px: 로그인 상태에서 ☁️ 보임", not p.evaluate("() => document.getElementById('syncPill').hidden"))
    check("390px: 로그인 상태에서도 필기체 로고가 잘리지 않음",
          p.evaluate("() => { const h = document.querySelector('.brand h1'); return h.scrollWidth <= h.clientWidth + 1; }"))
    p.screenshot(path=os.path.join(OUT, "v10_mobile_loggedin.png"))
    err_check(errs, "레이아웃")


# ══════════════════════ 10. 미니앱 ══════════════════════
def miniapp_section(browser):
    errs = []
    external = []
    ctx = mobile_ctx(browser)
    p = ctx.new_page()
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    p.on("request", lambda r: external.append(r.url) if not r.url.startswith(f"http://127.0.0.1:{MINI_PORT}") else None)
    now = int(time.time() * 1000)
    seed_items = [{"id": "m1", "text": "미니앱 3일 지난 내일 메모", "tags": ["할일"],
                   "created": now - 96 * H, "upd": now - 96 * H, "done": False, "pinned": False, "horizon": "tomorrow"}]
    p.add_init_script("if (!localStorage.getItem('memo_inbox_order')) localStorage.setItem('memo_inbox_order', %s)"
                      % json.dumps(json.dumps(["m1"])))
    p.add_init_script("if (!localStorage.getItem('memo_inbox_item_m1')) localStorage.setItem('memo_inbox_item_m1', %s)"
                      % json.dumps(json.dumps(seed_items[0])))
    p.goto(f"http://127.0.0.1:{MINI_PORT}/index.html", wait_until="load")
    p.wait_for_timeout(700)
    check("미니앱: 제목", p.title() == "성취자 인박스", p.title())
    check("미니앱: 헤더 로고", p.inner_text(".brand h1").strip() == "성취자 인박스", p.inner_text(".brand h1"))
    check("미니앱: 외부 요청 0건", not external, external[:3])
    check("미니앱: Now or Never 배너", "NOW OR NEVER" in p.inner_text("#nowBar"), p.inner_text("#nowBar").replace("\n", " | "))
    # 체크박스
    p.click("#input")
    p.type("#input", "[", delay=40)
    check("미니앱: '[' → ☐", p.input_value("#input") == "☐ ", repr(p.input_value("#input")))
    p.type("#input", "미니 체크", delay=20)
    p.keyboard.press("Enter")
    p.wait_for_timeout(420)
    order = p.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_order'))")
    first = p.evaluate("() => localStorage.getItem('memo_inbox_item_' + JSON.parse(localStorage.getItem('memo_inbox_order'))[0])")
    check("미니앱: 항목별 키에 ☐ 저장", "☐ 미니 체크" in first, first[:60])
    p.click(".item .chkline")
    p.wait_for_timeout(350)
    first2 = p.evaluate("() => localStorage.getItem('memo_inbox_item_' + JSON.parse(localStorage.getItem('memo_inbox_order'))[0])")
    check("미니앱: 카드에서 눌러 ☑", "☑ 미니 체크" in first2, first2[:60])
    # 목표
    p.click("#goalBtn")
    p.wait_for_timeout(350)
    p.fill('#goalSteps .gstep[data-i="0"]', "미니 1단계")
    p.click("#goalSave")
    p.wait_for_timeout(350)
    check("미니앱: 목표가 memo_inbox_goals에 저장",
          "미니 1단계" in (p.evaluate("() => localStorage.getItem('memo_inbox_goals')") or ""),
          p.evaluate("() => localStorage.getItem('memo_inbox_goals')")[:80])
    # 한 문장
    p.click("#weekView")
    p.wait_for_timeout(250)
    p.fill("#weekInput", "미니앱 한 문장")
    p.keyboard.press("Enter")
    p.wait_for_timeout(300)
    p.reload(wait_until="load")
    p.wait_for_timeout(600)
    check("미니앱: 새로고침해도 한 문장 유지", p.inner_text("#weekText") == "미니앱 한 문장", p.inner_text("#weekText"))
    check("미니앱: 새로고침해도 목표 유지", p.evaluate("() => localStorage.getItem('memo_inbox_goals')") != "null")
    check("미니앱: 메모는 그대로", p.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_order')).length") == 2,
          p.evaluate("() => localStorage.getItem('memo_inbox_order')"))
    shot(p, "v10_miniapp.png")
    err_check(errs, "미니앱")
    ctx.close()


def main():
    serve(HERE, PORT)
    if os.path.isdir(MINIAPP_DIR):
        serve(MINIAPP_DIR, MINI_PORT)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if want("brand"):
            brand_section(browser)
        if want("week"):
            week_section(browser)
        if want("goals"):
            goals_section(browser)
        if want("check"):
            check_section(browser)
        if want("number"):
            number_section(browser)
        if want("now"):
            now_section(browser)
        if want("noclass"):
            noclass_section(browser)
        if want("sync"):
            sync_section(browser)
        if want("layout"):
            layout_section(browser)
        if want("mini"):
            miniapp_section(browser)
        browser.close()

    ok = sum(1 for _, p, _ in results if p)
    total = len(results)
    print("\n%d/%d PASS" % (ok, total))
    if ok < total:
        print("FAILED:")
        for name, p, d in results:
            if not p:
                print(" -", name, "|", d)
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
