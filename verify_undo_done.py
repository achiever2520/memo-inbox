"""성취자 인박스 — 완료 [되돌리기] 토스트 + ✓ 완료됨 모아보기 + 기존 데이터 100% 보존 검증.

확인하는 것
- 카드 ✓(완료)를 누르면 `✓ 끝냈어요` 토스트에 **[되돌리기]** 버튼이 4.5초 떠 있고,
  누르면 즉시 `done=false`로 원복된다(저장소·화면·동기화 대상 upd까지).
- Now or Never 배너의 ✓를 잘못 눌러도 같은 토스트로 바로 되돌릴 수 있다(배너도 되살아남).
- 필터 줄 **`✓ 완료됨 (N)`** 칩 → 끝낸 메모만 모아 보고, 카드 왼쪽 ✓를 다시 눌러 되살린다.
  꼬리표·시점·⭐ 필터와 함께 걸린다. 끝낸 메모에는 언제든 체크 동그라미가 보인다.
- 예전 메모(텍스트·꼬리표·⭐·시점·사진·고정)·목표·한 문장·꼬리표 규칙은 한 글자도 바뀌지 않는다.
- 390·1280 가로 넘침 0, 콘솔 오류 0, 미니앱 판본도 같은 동작.

실행:
  LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \\
    python3 projects/memo-inbox/verify_undo_done.py

  라이브: MEMO_BASE="https://achiever2520.github.io/memo-inbox/" python3 projects/memo-inbox/verify_undo_done.py

  한 구역만: MEMO_SECTIONS=undo,now,filter,preserve,layout,mini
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
PORT = 8813
MINI_PORT = 8814
BASE = os.environ.get("MEMO_BASE", "")
SECTIONS = os.environ.get("MEMO_SECTIONS", "")
OUT = "/workspace/downloads"
SHOTS = "/workspace/browser/v11"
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
IMG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="


def seed_state():
    """v10까지 쓰던 모양 그대로 — 깨달음이 끝난 메모, 사진·⭐·시점·고정 포함."""
    now = int(time.time() * 1000)
    items = [
        # 아직 안 끝난 할일(카드 ✓를 눌러 되돌리기 검사)
        {"id": "h1", "text": "미스터카츠 이중결제 환불 문의 전화하기", "tags": ["할일"],
         "created": now - 3 * H, "upd": now - 3 * H, "done": False, "pinned": False},
        # 이미 끝낸 메모 — 꼬리표에 할일이 없어도 되살릴 수 있어야 한다
        {"id": "d1", "text": "예전 깨달음 — 결국 본질을 반복하는 사람이 이긴다", "tags": ["깨달음"],
         "created": now - 26 * H, "upd": now - 26 * H, "done": True, "pinned": False},
        # 끝낸 할일 + 시점
        {"id": "d2", "text": "지그재그 니트 주문 취소하기", "tags": ["할일", "쇼핑·생활"],
         "created": now - 50 * H, "upd": now - 50 * H, "done": True, "pinned": False, "horizon": "week"},
        # 안 끝난 별·사진·고정 메모(건드리면 안 됨)
        {"id": "s1", "text": "릴스 후킹 첫 문장 다시 써보기", "tags": ["콘텐츠소재"],
         "created": now - 8 * H, "upd": now - 8 * H, "done": False, "pinned": True, "star": True,
         "images": [IMG]},
        # 시점만 있는 안 끝난 메모(카드 ✓ 있음)
        {"id": "t1", "text": "어제 만든 내일 메모", "tags": [],
         "created": now - 2 * H, "upd": now - 2 * H, "done": False, "pinned": False, "horizon": "tomorrow"},
    ]
    return {"v": 1, "updatedAt": now, "items": items, "deleted": {},
            "rules": [{"key": "할일", "color": "#2E7DF7", "bg": "#E7F0FE", "todo": True, "kw": {"해야": 2}},
                      {"key": "깨달음", "color": "#6C5CE7", "bg": "#EFECFF", "kw": {"깨달": 3}},
                      {"key": "쇼핑·생활", "color": "#0E9F6E", "bg": "#E3F7EF", "kw": {"주문": 2}},
                      {"key": "콘텐츠소재", "color": "#D97706", "bg": "#FEF3C7", "kw": {"릴스": 3}}],
            "rulesUpdatedAt": 1000,
            "goals": {"weekly": {"text": "지금 하는 일을 끝까지", "at": now - 5 * H},
                      "steps": ["1단계 목표", "", "", "", "", "", "", "", ""], "stepsAt": now - 6 * H,
                      "year": [{"id": "y1", "title": "1년 실행 항목", "status": "doing", "progress": 40,
                                "memo": "상황 메모", "at": now - 7 * H}], "yearAt": now - 7 * H,
                      "updatedAt": now - 7 * H}}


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
        if (anc.classList && (anc.classList.contains('filters') || anc.classList.contains('sheet') ||
            anc.classList.contains('copybox') || anc.classList.contains('hzseg'))) inScroller = true;
        anc = anc.parentElement;
      }
      if (!inScroller) bad.push((el.id || el.className || el.tagName) + ':' + Math.round(r.right));
    }
  });
  window.scrollTo(400, 0);
  const sx = window.scrollX;
  window.scrollTo(0, 0);
  return {vw: vw, docSW: de.scrollWidth, bodySW: b.scrollWidth, sx: sx,
          badCount: bad.length, bad: bad.slice(0, 5)};
}"""


def no_overflow(page, label):
    r = page.evaluate(OVERFLOW_JS)
    ok = r["docSW"] <= r["vw"] and r["sx"] == 0 and r["badCount"] == 0
    check(f"{label}: 가로 넘침 없음", ok, r)
    return ok


def mobile_ctx(browser, w=390, h=844):
    return browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                               is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")


def desktop_ctx(browser, w=1280, h=800):
    return browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul")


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


def by_id(page, i):
    for it in items(page):
        if it["id"] == i:
            return it
    return {}


def toast_state(page):
    return page.evaluate("""() => {
      const el = document.getElementById('toast');
      const b = document.getElementById('toastAct');
      return {cls: el.className, text: el.innerText, btn: b ? b.innerText : null,
              pe: getComputedStyle(el).pointerEvents, op: getComputedStyle(el).opacity};
    }""")


def click_check(page, item_id):
    page.evaluate("""(id) => {
      const art = document.querySelector('.item[data-id="' + id + '"]');
      art.querySelector('[data-act="done"]').click();
    }""", item_id)


def err_check(errors, label):
    real = [e for e in errors if "favicon" not in e and "Failed to load resource" not in e]
    check(f"{label}: 콘솔·페이지 오류 0", not real, real[:3])


# ══════════════════════ 1. 완료 토스트 [되돌리기] ══════════════════════
def undo_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=seed_state())
    upd0 = by_id(p, "h1")["upd"]
    check("되돌리기: 처음엔 h1 안 끝남", by_id(p, "h1")["done"] is False)
    p.wait_for_timeout(5)
    click_check(p, "h1")
    p.wait_for_timeout(300)
    check("되돌리기: ✓를 누르면 끝남", by_id(p, "h1")["done"] is True)
    check("되돌리기: 완료할 때 upd 갱신(동기화 대상)", by_id(p, "h1")["upd"] > upd0,
          f"{upd0} → {by_id(p, 'h1')['upd']}")
    t = toast_state(p)
    check("되돌리기: 토스트 문구 '✓ 끝냈어요'", "끝냈어요" in t["text"], t["text"].replace("\n", " | "))
    check("되돌리기: 토스트에 [되돌리기] 버튼", t["btn"] == "되돌리기", t["btn"])
    check("되돌리기: 버튼을 누를 수 있음(pointer-events)", t["pe"] == "auto" and float(t["op"]) > 0.9, t["pe"])
    btn_box = p.evaluate("""() => { const r = document.getElementById('toastAct').getBoundingClientRect();
      return {w: r.width, h: r.height}; }""")
    check("되돌리기: 버튼이 손가락으로 누를 크기", btn_box["h"] >= 24 and btn_box["w"] >= 44, btn_box)
    shot(p, "v11_undo_toast.png")
    p.wait_for_timeout(2300)          # 일반 토스트(1.9초)보다 오래 떠 있어야 한다
    t2 = toast_state(p)
    check("되돌리기: 2.6초 지나도 아직 떠 있음", "show" in t2["cls"] and t2["btn"] == "되돌리기", t2["cls"])
    p.click("#toastAct")
    p.wait_for_timeout(350)
    check("되돌리기: 누르면 즉시 done=false", by_id(p, "h1")["done"] is False)
    check("되돌리기: 원복도 upd 갱신", by_id(p, "h1")["upd"] > upd0, by_id(p, "h1")["upd"])
    check("되돌리기: 카드가 다시 안 끝난 모습", p.evaluate(
        """() => { const a = document.querySelector('.item[data-id="h1"]');
           return !a.classList.contains('done') && a.querySelector('.check').getAttribute('aria-pressed') === 'false'; }"""))
    t3 = p.evaluate("() => document.getElementById('toast').innerText")
    check("되돌리기: 원복 토스트 안내", "되돌렸어요" in t3, t3.replace("\n", " | "))
    check("되돌리기: 버튼은 사라짐", p.evaluate("() => !document.getElementById('toastAct')"))

    # 다시 끝내고 4.5초 뒤에는 저절로 사라진다
    click_check(p, "h1")
    p.wait_for_timeout(300)
    p.wait_for_timeout(4700)
    t4 = toast_state(p)
    check("되돌리기: 4.5초 뒤 토스트는 사라짐", "show" not in t4["cls"], t4["cls"])

    # 끝낸 메모는 꼬리표에 할일이 없어도 되살릴 동그라미가 보인다
    chk = p.evaluate("""() => { const a = document.querySelector('.item[data-id="d1"]');
      const b = a && a.querySelector('.check');
      return b ? {pressed: b.getAttribute('aria-pressed'), title: b.getAttribute('title'), w: b.getBoundingClientRect().width} : null; }""")
    check("되돌리기: 끝낸 메모에 체크 동그라미가 보임", chk is not None and chk["pressed"] == "true", chk)
    check("되돌리기: 그 동그라미는 '완료 취소' 안내", chk and "완료 취소" in (chk["title"] or ""), chk)
    click_check(p, "d1")
    p.wait_for_timeout(300)
    check("되돌리기: 끝낸 메모도 눌러서 되살아남", by_id(p, "d1")["done"] is False)
    err_check(errs, "되돌리기")
    no_overflow(p, "되돌리기")
    ctx.close()


# ══════════════════════ 2. Now or Never ✓ 되돌리기 ══════════════════════
def now_undo_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    st = seed_state()
    now = int(time.time() * 1000)
    st["items"] = [
        {"id": "n1", "text": "사흘 지난 내일 메모", "tags": ["할일"], "created": now - 96 * H,
         "upd": now - 96 * H, "done": False, "pinned": False, "horizon": "tomorrow"},
        {"id": "n2", "text": "사흘 지난 일주일 메모", "tags": ["할일"], "created": now - 80 * H,
         "upd": now - 80 * H, "done": False, "pinned": False, "horizon": "week"},
    ] + st["items"]
    p = open_page(ctx, errs, seed=st)
    check("Now 되돌리기: 배너에 2건", p.inner_text(".now-n") == "2", p.inner_text(".now-n"))
    p.click(".now-done")
    p.wait_for_timeout(350)
    check("Now 되돌리기: ✓로 끝내면 1건", p.inner_text(".now-n") == "1", p.inner_text(".now-n"))
    t = toast_state(p)
    check("Now 되돌리기: 여기에도 [되돌리기]", t["btn"] == "되돌리기", t["text"].replace("\n", " | "))
    p.click("#toastAct")
    p.wait_for_timeout(350)
    check("Now 되돌리기: 누르면 다시 2건(배너 복귀)", p.inner_text(".now-n") == "2", p.inner_text(".now-n"))
    check("Now 되돌리기: 그 메모 done=false", by_id(p, "n1")["done"] is False)
    err_check(errs, "Now 되돌리기")
    ctx.close()


# ══════════════════════ 3. ✓ 완료됨 필터 ══════════════════════
def done_filter_section(browser):
    errs = []
    ctx = mobile_ctx(browser)
    p = open_page(ctx, errs, seed=seed_state())
    chips = p.inner_text("#filters")
    check("완료 필터: 필터 줄에 '✓ 완료됨' 칩", "완료됨" in chips, chips.replace("\n", " | ")[:120])
    chip = p.evaluate("""() => { const b = document.querySelector('.chip.donec');
      return b ? {txt: b.innerText.replace(/\\s+/g, ' ').trim(), pressed: b.getAttribute('aria-pressed'),
                  h: b.getBoundingClientRect().height} : null; }""")
    check("완료 필터: 칩에 개수 N", chip and chip["txt"].replace(" ", "") == "✓완료됨2", chip and chip["txt"])
    check("완료 필터: 처음엔 꺼져 있음", chip and chip["pressed"] == "false", chip and chip["pressed"])
    check("완료 필터: 칩이 누를 크기", chip and chip["h"] >= 30, chip and chip["h"])

    p.click(".chip.donec")
    p.wait_for_timeout(300)
    check("완료 필터: 누르면 켜짐(aria-pressed)", p.get_attribute(".chip.donec", "aria-pressed") == "true")
    n = p.eval_on_selector_all("#feed .item", "e => e.length")
    alldone = p.eval_on_selector_all("#feed .item", "e => e.every(a => a.classList.contains('done'))")
    check("완료 필터: 끝낸 메모만 2개", n == 2 and alldone, f"{n} / allDone={alldone}")
    ids = p.eval_on_selector_all("#feed .item", "e => e.map(a => a.dataset.id).sort()")
    check("완료 필터: d1·d2만 보임", ids == ["d1", "d2"], ids)
    shot(p, "v11_done_filter.png")
    check("완료 필터: 끝낸 보기에서 흐림이 덜함", p.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('#feed .item.done')).opacity) >= 0.8"),
        p.eval_on_selector("#feed .item.done", "e => getComputedStyle(e).opacity"))
    no_overflow(p, "완료 필터")

    # 카드 왼쪽 ✓를 다시 눌러 되살리기
    before = p.inner_text(".chip.donec")
    p.evaluate("""() => document.querySelector('.item[data-id="d2"] [data-act="done"]').click()""")
    p.wait_for_timeout(350)
    check("완료 필터: 체크를 다시 누르면 done=false", by_id(p, "d2")["done"] is False)
    ids2 = p.eval_on_selector_all("#feed .item", "e => e.map(a => a.dataset.id)")
    check("완료 필터: 되살린 메모는 목록에서 빠짐", "d2" not in ids2 and len(ids2) == 1, ids2)
    after = p.inner_text(".chip.donec")
    check("완료 필터: 칩 개수가 1로 줄어듦", "1" in after.replace("✓", "") and after != before,
          f"{before.replace(chr(10),' ')} → {after.replace(chr(10),' ')}")
    check("완료 필터: 되살리면 [되돌리기]가 아니라 바로 안내", "다시 할 일로 돌려놨어요" in p.inner_text("#toast")
          and not p.evaluate("() => !!document.getElementById('toastAct')"),
          p.inner_text("#toast").replace("\n", " | "))

    # 새로고침해도 되살린 상태 유지
    p.reload(wait_until="load")
    p.wait_for_timeout(600)
    check("완료 필터: 새로고침해도 d2는 안 끝남", by_id(p, "d2")["done"] is False)
    check("완료 필터: 새로고침하면 필터는 꺼짐(전체)", p.get_attribute(".chip.donec", "aria-pressed") == "false")

    # 꼬리표·⭐ 필터와 함께 걸린다
    p.click("#filters .chip[data-filter='할일']")
    p.wait_for_timeout(250)
    click_check(p, "h1")                     # '할일' 메모 하나를 끝내고
    p.wait_for_timeout(300)
    p.click(".chip.donec")
    p.wait_for_timeout(300)
    ids3 = p.eval_on_selector_all("#feed .item", "e => e.map(a => a.dataset.id)")
    check("완료 필터: '할일' + 완료 함께 걸림", ids3 == ["h1"], ids3)

    # 필터를 모두 끄면 다시 전부 보임
    p.click("#filters .chip[data-filter='전체']")
    p.wait_for_timeout(200)
    p.click(".chip.donec")
    p.wait_for_timeout(300)
    n_all = p.eval_on_selector_all("#feed .item", "e => e.length")
    check("완료 필터: 칩을 다시 누르면 전체로 복귀", n_all == 5, n_all)

    # 끝낸 메모가 없을 때
    ctx2 = mobile_ctx(browser)
    st = seed_state()
    for it in st["items"]:
        it["done"] = False
    p2 = open_page(ctx2, errs, seed=st)
    p2.click(".chip.donec")
    p2.wait_for_timeout(300)
    empty = p2.inner_text("#feed")
    check("완료 필터: 끝낸 게 없으면 안내", "끝낸 메모가 아직 없어요" in empty, empty.replace("\n", " | ")[:100])
    check("완료 필터: 빈 화면 아이콘 ✓", p2.inner_text("#feed .big").strip() == "✓", p2.inner_text("#feed .big"))
    check("완료 필터: 0개 표시", p2.inner_text(".chip.donec").replace(" ", "").endswith("0"),
          p2.inner_text(".chip.donec").replace("\n", " "))
    ctx2.close()
    err_check(errs, "완료 필터")
    ctx.close()


# ══════════════════════ 4. 기존 데이터 100% 보존 ══════════════════════
def preserve_section(browser):
    errs = []
    ctx = desktop_ctx(browser)
    p = open_page(ctx, errs, seed=seed_state())
    before = store(p)
    check("보존: 처음 메모 5개", len(before["items"]) == 5, len(before["items"]))
    check("보존: 한 문장 그대로", before["goals"]["weekly"]["text"] == "지금 하는 일을 끝까지")
    check("보존: 9단계 목표 그대로", before["goals"]["steps"][0] == "1단계 목표")

    # 완료 → 되돌리기 → 완료 → 필터로 체크 풀기 → 다시 끝내기까지 전부 돌린 뒤 비교
    click_check(p, "h1")
    p.wait_for_timeout(250)
    p.click("#toastAct")
    p.wait_for_timeout(250)
    click_check(p, "h1")
    p.wait_for_timeout(250)
    p.click(".chip.donec")
    p.wait_for_timeout(250)
    p.evaluate("""() => document.querySelector('.item[data-id="d1"] [data-act="done"]').click()""")
    p.wait_for_timeout(300)
    click_check(p, "h1")
    p.wait_for_timeout(300)

    after = store(p)
    b_ids = [i["id"] for i in before["items"]]
    a_ids = [i["id"] for i in after["items"]]
    check("보존: 메모 id 목록 그대로(삭제·추가 없음)", b_ids == a_ids, a_ids)
    same_text = all(by_id(p, i["id"])["text"] == i["text"] for i in before["items"])
    check("보존: 본문 한 글자도 안 바뀜", same_text)
    for field in ("tags", "created", "pinned", "star", "horizon", "images"):
        same = all(json.dumps(by_id(p, i["id"]).get(field), sort_keys=True) == json.dumps(i.get(field), sort_keys=True)
                   for i in before["items"])
        check(f"보존: {field} 그대로", same,
              [i["id"] for i in before["items"] if json.dumps(by_id(p, i['id']).get(field), sort_keys=True) != json.dumps(i.get(field), sort_keys=True)])
    check("보존: deleted 기록 추가 없음", after.get("deleted") == before.get("deleted"), after.get("deleted"))
    def norm_rules(rs):
        return [(r.get("key"), r.get("color"), r.get("bg"), bool(r.get("todo")),
                 json.dumps(r.get("kw") or {}, sort_keys=True, ensure_ascii=False)) for r in (rs or [])]

    check("보존: 꼬리표 규칙 그대로(이름·색·낱말)", norm_rules(after.get("rules")) == norm_rules(before.get("rules")),
          norm_rules(after.get("rules")))
    check("보존: rulesUpdatedAt 그대로", after.get("rulesUpdatedAt") == before.get("rulesUpdatedAt"))
    check("보존: 목표(9단계·1년·한 문장) 그대로",
          json.dumps(after.get("goals"), sort_keys=True) == json.dumps(before.get("goals"), sort_keys=True))
    # 바뀌어야 하는 것은 done·upd 뿐
    diff_ids = set()
    for i in before["items"]:
        a = by_id(p, i["id"])
        if a.get("done") != i.get("done") or a.get("upd") != i.get("upd"):
            diff_ids.add(i["id"])
    extra = set()
    for i in before["items"]:
        a = by_id(p, i["id"])
        for k in a:
            if k not in ("done", "upd") and a[k] != i.get(k):
                extra.add((i["id"], k))
    check("보존: 바뀐 필드는 done·upd 뿐", not extra, sorted(extra)[:5])
    check("보존: 건드린 메모만 바뀜", diff_ids <= {"h1", "d1"}, sorted(diff_ids))

    # 목표 시트·한 문장도 그대로 열린다(저장 안 하고 닫기)
    p.click("#goalBtn")
    p.wait_for_timeout(350)
    check("보존: 목표 시트에 1단계 그대로", p.input_value('#goalSteps .gstep[data-i="0"]') == "1단계 목표",
          p.input_value('#goalSteps .gstep[data-i="0"]'))
    p.click("#goalClose")
    p.wait_for_timeout(300)
    check("보존: 닫기만 하면 목표 그대로", json.dumps(store(p).get("goals"), sort_keys=True) == json.dumps(before.get("goals"), sort_keys=True))
    check("보존: 헤더 한 문장 그대로", "지금 하는 일을 끝까지" in p.inner_text("#weekBar"), p.inner_text("#weekBar").replace("\n", " | "))
    err_check(errs, "보존")
    ctx.close()


# ══════════════════════ 5. 레이아웃 ══════════════════════
def layout_section(browser):
    errs = []
    for w, h, label in [(360, 800, "360px"), (390, 844, "390px"), (414, 896, "414px"), (1280, 800, "1280px"), (1440, 900, "1440px")]:
        ctx = mobile_ctx(browser, w, h) if w < 720 else desktop_ctx(browser, w, h)
        p = open_page(ctx, errs, seed=seed_state())
        p.click(".chip.donec")
        p.wait_for_timeout(300)
        no_overflow(p, f"완료 보기 {label}")
        # 토스트 위에서도 넘침 없음
        p.evaluate("""() => document.querySelector('.item[data-id="d2"] [data-act="done"]').click()""")
        p.wait_for_timeout(300)
        no_overflow(p, f"완료 보기+토스트 {label}")
        if label == "390px":
            shot(p, "v11_done_filter_mobile_toast.png")
        p.click(".chip.donec")
        p.wait_for_timeout(200)
        ctx.close()
    err_check(errs, "레이아웃")


# ══════════════════════ 6. 미니앱 ══════════════════════
def miniapp_section(browser):
    errs = []
    external = []
    ctx = mobile_ctx(browser)
    p = ctx.new_page()
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    p.on("request", lambda r: external.append(r.url) if not r.url.startswith(f"http://127.0.0.1:{MINI_PORT}") else None)
    now = int(time.time() * 1000)
    seed_items = [
        {"id": "m1", "text": "미니 끝낸 메모", "tags": ["할일"], "created": now - 30 * H, "upd": now - 30 * H,
         "done": True, "pinned": False},
        {"id": "m2", "text": "미니 안 끝난 메모", "tags": ["할일"], "created": now - 5 * H, "upd": now - 5 * H,
         "done": False, "pinned": False},
        {"id": "m3", "text": "미니 깨달음 메모", "tags": ["깨달음"], "created": now - 8 * H, "upd": now - 8 * H,
         "done": False, "pinned": False},
    ]
    p.add_init_script("if (!localStorage.getItem('memo_inbox_order')) localStorage.setItem('memo_inbox_order', %s)"
                      % json.dumps(json.dumps([i["id"] for i in seed_items])))
    for it in seed_items:
        p.add_init_script("if (!localStorage.getItem('memo_inbox_item_%s')) localStorage.setItem('memo_inbox_item_%s', %s)"
                          % (it["id"], it["id"], json.dumps(json.dumps(it))))
    p.goto(f"http://127.0.0.1:{MINI_PORT}/index.html", wait_until="load")
    p.wait_for_timeout(700)
    check("미니앱: 외부 요청 0건", not external, external[:3])
    chip = p.evaluate("""() => { const b = document.querySelector('.chip.donec');
      return b ? b.innerText.replace(/\\s+/g, ' ').trim() : null; }""")
    check("미니앱: ✓ 완료됨 칩", chip and chip.replace(" ", "") == "✓완료됨1", chip)
    p.click(".chip.donec")
    p.wait_for_timeout(300)
    ids = p.eval_on_selector_all("#feed .item", "e => e.map(a => a.dataset.id)")
    check("미니앱: 완료 필터에 끝낸 메모만", ids == ["m1"], ids)
    p.evaluate("""() => document.querySelector('.item[data-id="m1"] [data-act="done"]').click()""")
    p.wait_for_timeout(350)
    first = p.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_item_m1'))")
    check("미니앱: 필터에서 체크를 풀면 저장소에도 반영", first["done"] is False, first.get("done"))
    check("미니앱: 되살리면 목록에서 빠짐", p.eval_on_selector_all("#feed .item", "e => e.length") == 0,
          p.eval_on_selector_all("#feed .item", "e => e.length"))
    p.click(".chip.donec")
    p.wait_for_timeout(250)
    p.evaluate("""() => document.querySelector('.item[data-id="m2"] [data-act="done"]').click()""")
    p.wait_for_timeout(300)
    t = toast_state(p)
    check("미니앱: 완료 토스트에 [되돌리기]", t["btn"] == "되돌리기" and "끝냈어요" in t["text"], t["text"].replace("\n", " | "))
    p.click("#toastAct")
    p.wait_for_timeout(300)
    check("미니앱: 되돌리기 동작", p.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_item_m2'))")["done"] is False)
    shot(p, "v11_miniapp_done.png")
    err_check(errs, "미니앱")
    no_overflow(p, "미니앱")
    ctx.close()


def main():
    serve(HERE, PORT)
    if os.path.isdir(MINIAPP_DIR):
        serve(MINIAPP_DIR, MINI_PORT)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if want("undo"):
            undo_section(browser)
        if want("now"):
            now_undo_section(browser)
        if want("filter"):
            done_filter_section(browser)
        if want("preserve"):
            preserve_section(browser)
        if want("layout"):
            layout_section(browser)
        if want("mini"):
            miniapp_section(browser)
        browser.close()
    ok = sum(1 for _, r, _ in results if r)
    print(f"\n{ok}/{len(results)} PASS")
    fails = [n for n, r, _ in results if not r]
    if fails:
        print("FAILED:", ", ".join(fails))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
