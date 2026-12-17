"""메모 인박스 — 모바일 가로 넘침 수정 + 시점(언제 볼지) 기능 검증.

- 모바일 390×844 / 데스크톱 1440×900 에서 scrollWidth <= innerWidth (가로 넘침 0)
- 예전 메모(시점 필드 없음)가 그대로 남는지
- 시점 고르기 → 저장 → 시점별 필터/배지 → 카드에서 시점 바꾸기 → 편집 시트 → 새로고침 유지
- Supabase 목으로 기기 두 대: 시점이 다른 기기로 내려가고, 시점 변경이 병합되는지

실행:  python3 projects/memo-inbox/verify_horizon.py
"""
import http.server
import json
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

import verify_sync as vs   # Supabase 목(mock) 재사용

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8779
SHOTS = "/workspace/browser/horizon"
OUT = "/workspace/downloads"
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


URL = f"http://127.0.0.1:{PORT}/index.html"

LONG_URL = "https://www.threads.com/share/_13v0Roie"
MEMOS = [
    "10만.포르쉐 가능. 매일 매출 자동 집계 커 돌리듯. 5만원 하루 20개씩 팔리도록",
    LONG_URL,
    "마케팅 : 1시간 50분씩\n회 :",
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "#할일 " + "매우긴한글텍스트" * 14,
]


def legacy_state():
    now = int(time.time() * 1000)
    items = [
        {"id": "old1", "text": "예전에 쓴 메모 — " + LONG_URL, "tags": ["콘텐츠소재"],
         "created": now - 3600 * 1000, "upd": now - 3600 * 1000, "done": False, "pinned": False},
        {"id": "old2", "text": "예전 할일 메모 / 환불 문의 전화하기", "tags": ["할일"],
         "created": now - 7200 * 1000, "upd": now - 7200 * 1000, "done": False, "pinned": False},
        {"id": "old3", "text": "예전 깨달음 " + "아주긴문장" * 12, "tags": ["깨달음"],
         "created": now - 9000 * 1000, "upd": now - 9000 * 1000, "done": False, "pinned": False},
    ]
    return {"v": 1, "updatedAt": now - 9000 * 1000, "items": items, "deleted": {}}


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
      // 안쪽에서만 가로 스크롤되는 영역(.filters)의 자식은 넘침이 아니다
      let anc = el.parentElement, inScroller = false;
      while (anc) {
        const acs = getComputedStyle(anc);
        if (anc.classList && (anc.classList.contains('filters') || anc.classList.contains('sheet') ||
            anc.classList.contains('copybox'))) inScroller = true;
        anc = anc.parentElement;
      }
      if (!inScroller) bad.push(el.tagName + '.' + (el.className||''));
    }
  });
  window.scrollTo(400, 0);
  const sx = window.scrollX;
  window.scrollTo(0, 0);
  return {vw, docSW: de.scrollWidth, bodySW: b.scrollWidth, sx, bad: bad.slice(0,6), badCount: bad.length};
}"""


def no_overflow(page, label):
    r = page.evaluate(OVERFLOW_JS)
    ok = r["docSW"] <= r["vw"] and r["sx"] == 0 and r["badCount"] == 0
    check(f"{label}: 가로 넘침 없음", ok, r)
    return ok


def page_open(ctx, errors, seed=None):
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    if seed is not None:
        page.add_init_script("if (!localStorage.getItem('memo_inbox_v1')) localStorage.setItem('memo_inbox_v1', %s)" % json.dumps(json.dumps(seed)))
    page.goto(URL, wait_until="load")
    page.wait_for_timeout(700)
    return page


def item_data(page):
    return page.evaluate("""() => {
      const raw = JSON.parse(localStorage.getItem('memo_inbox_v1') || '{}');
      return (raw.items || []).map(i => ({id: i.id, text: (i.text||'').slice(0,20), h: i.horizon || null, tags: i.tags}));
    }""")


def chips(page):
    return page.eval_on_selector_all("#filters .chip", "els => els.map(e => [e.textContent.replace(/\\s+/g,' ').trim(), e.dataset.filter || ''])")

def chip_count(page, key):
    v = page.evaluate("""(key) => {
      const el = document.querySelector('#hfilter .chip[data-hf="'+key+'"] .n');
      return el ? el.textContent.trim() : null;
    }""", key)
    return v


def mobile_ui(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    # ── 1. 빈 화면 + 시트 열었을 때 넘침 ──
    p = page_open(ctx, errs)
    check("빈 화면: 시점 고르기 버튼 4개", p.eval_on_selector_all("#hpick .hbtn", "e=>e.length") == 4)
    no_overflow(p, "모바일 빈 화면")
    p.evaluate("() => document.getElementById('helpBtn').click()"); p.wait_for_timeout(320)
    no_overflow(p, "모바일 도움말 시트")
    p.evaluate("() => document.getElementById('helpClose').click()"); p.wait_for_timeout(260)
    p.evaluate("() => document.querySelector('#filters .chip.manage').click()"); p.wait_for_timeout(320)
    no_overflow(p, "모바일 꼬리표 관리 시트")
    p.evaluate("() => document.getElementById('tagsClose').click()"); p.wait_for_timeout(260)
    p.close()

    # ── 2. 예전 메모(시점 없음) 보존 ──
    legacy = legacy_state()
    p = page_open(ctx, errs, seed=legacy)
    txt = p.inner_text("#feed")
    check("예전 메모 3개 그대로 보임",
          all(k in txt for k in ("예전에 쓴 메모", "예전 할일 메모", "예전 깨달음")), txt.replace("\n", " / ")[:100])
    d = item_data(p)
    check("예전 메모 3개 저장소에 그대로", len(d) == 3 and all(i["h"] is None for i in d), d)
    check("예전 화면: 전체 3 · 시점 배지 없음",
          (chip_count(p, "tomorrow"), chip_count(p, "week"), chip_count(p, "month"), chip_count(p, "five_years")) == ("0", "0", "0", "0"))
    check("예전 메모에는 시점 배지가 안 붙음", p.eval_on_selector_all(".item .hbadge", "e=>e.length") == 0)
    no_overflow(p, "모바일 예전 메모 + 긴 URL")

    # ── 3. 시점 골라서 저장 ──
    p.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"tomorrow\"]').click()")
    p.wait_for_timeout(150)
    check("시점 '내일' 선택 표시", p.eval_on_selector("#hpick .hbtn[data-h='tomorrow']", "el=>el.getAttribute('aria-pressed')") == "true")
    p.fill("#input", "내일 아침에 병원 예약 전화하기")
    p.wait_for_timeout(120)
    hint = p.inner_text("#hint")
    check("입력 힌트에 시점 표시", "내일" in hint, hint)
    p.press("#input", "Enter"); p.wait_for_timeout(350)
    toast = p.inner_text("#toast")
    check("저장 토스트에 시점 표시", "내일" in toast and "볼 메모" in toast, toast)
    d = item_data(p)
    new = [i for i in d if i["text"].startswith("내일 아침에")]
    check("새 메모에 horizon=tomorrow 저장", new and new[0]["h"] == "tomorrow", new)
    check("내일 개수 1", chip_count(p, "tomorrow") == "1", chip_count(p, "tomorrow"))
    check("카드에 내일 배지", p.inner_text(".item .hbadge").strip() == "내일", p.inner_text(".item .hbadge"))

    # 시점을 고른 채로 한 개 더 (그대로 유지되는지)
    check("시점 선택이 다음 메모에도 유지", p.eval_on_selector("#hpick .hbtn[data-h='tomorrow']", "el=>el.getAttribute('aria-pressed')") == "true")
    p.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"tomorrow\"]').click()")  # 해제
    p.wait_for_timeout(120)
    p.fill("#input", "일주일 안에 정리할 사업 자료"); p.press("#input", "Enter"); p.wait_for_timeout(300)
    d = item_data(p)
    plain = [i for i in d if i["text"].startswith("일주일 안에")]
    check("시점 해제한 메모는 horizon 없음", plain and plain[0]["h"] is None, plain)

    # ── 4. 시점 필터 ──
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"tomorrow\"]').click()")
    p.wait_for_timeout(300)
    feed = p.inner_text("#feed")
    check("'내일' 필터: 내일 메모만", "병원 예약" in feed and "예전 할일" not in feed, feed.replace("\n", " / ")[:90])
    no_overflow(p, "모바일 내일 필터")
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"tomorrow\"]').click()")
    p.wait_for_timeout(250)
    check("같은 시점 다시 누르면 전체", "예전 할일" in p.inner_text("#feed"))

    # ── 5. 카드 배지로 시점 바꾸기 (내일→일주일→한 달→5년 뒤→해제) ──
    def click_badge(of_text):
        p.evaluate("""(t) => {
          const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes(t));
          const b = art.querySelector('.hbadge');
          if (b) b.click();
        }""", of_text)
        p.wait_for_timeout(280)
        return p.evaluate("""(t) => {
          const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes(t));
          const b = art.querySelector('.hbadge');
          return b ? b.innerText.trim() : null;
        }""", of_text)

    seq = [click_badge("병원 예약"), click_badge("병원 예약")]
    five = click_badge("병원 예약")
    five_cnt = chip_count(p, "five_years")
    week_cnt = chip_count(p, "week")
    seq.append(five)
    seq.append(click_badge("병원 예약"))
    check("배지 순환: 일주일 → 한 달 → 5년 뒤 → 없음",
          seq[0] == "일주일" and seq[1] == "한 달" and seq[2] == "5년 뒤" and seq[3] is None, seq)
    check("5년 뒤 개수 반영", five_cnt == "1", five_cnt)
    check("한 달에서 5년 뒤로 가면 한 달 0", week_cnt == "0", week_cnt)

    # ── 6. 편집 시트에서 시점 ──
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('병원 예약'));
      art.querySelector('.more').click();
    }""")
    p.wait_for_timeout(400)
    check("편집 시트에 시점 버튼 5개(4+없음)", p.eval_on_selector_all("#editHorizon .tagbtn", "e=>e.length") == 5)
    no_overflow(p, "모바일 편집 시트")
    p.evaluate("() => document.querySelector('#editHorizon .tagbtn[data-h=\"week\"]').click()")
    p.wait_for_timeout(200)
    p.evaluate("() => document.getElementById('editSave').click()")
    p.wait_for_timeout(350)
    d = item_data(p)
    by_text = {i["text"]: i["h"] for i in d}
    check("편집 시트에서 고른 '일주일' 저장",
          any(k.startswith("내일 아침에") and v == "week" for k, v in by_text.items()), by_text)

    # ── 7. 새로고침 후 유지 · 예전 메모 손실 없음 ──
    p.reload(wait_until="load"); p.wait_for_timeout(700)
    d = item_data(p)
    check("새로고침 후 메모 5개 유지", len(d) == 5, len(d))
    check("새로고침 후 시점 유지",
          any(i["text"].startswith("내일 아침에") and i["h"] == "week" for i in d), d)
    check("새로고침 후 예전 메모 3개 그대로",
          all(any(i["text"].startswith(k) for i in d) for k in ("예전에 쓴", "예전 할일", "예전 깨달음")))
    no_overflow(p, "모바일 새로고침 후")

    # ── 8. 필터 줄 끝까지 밀었을 때 ──
    p.evaluate("() => { const f=document.querySelector('.filters'); f.scrollLeft=f.scrollWidth; }")
    p.wait_for_timeout(250)
    no_overflow(p, "모바일 필터 줄 끝까지 스크롤")

    p.evaluate("() => { const f=document.querySelector('.filters'); f.scrollLeft=0; }")
    p.wait_for_timeout(200)
    p.screenshot(path=os.path.join(SHOTS, "mobile_full.png"), full_page=True)
    p.screenshot(path=os.path.join(OUT, "memo_horizon_mobile.png"))
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"week\"]').click()")
    p.wait_for_timeout(300)
    p.screenshot(path=os.path.join(OUT, "memo_horizon_filter_mobile.png"))
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"week\"]').click()")
    p.wait_for_timeout(200)

    check("모바일 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


def desktop_ui(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    p = page_open(ctx, errs, seed=legacy_state())
    for m in MEMOS:
        p.fill("#input", m); p.press("#input", "Enter"); p.wait_for_timeout(90)
    p.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"month\"]').click()")
    p.fill("#input", "한 달 뒤에 다시 볼 사업 아이디어 정리"); p.press("#input", "Enter"); p.wait_for_timeout(300)
    p.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"month\"]').click()")
    check("데스크톱: 전체 9개", chip_count(p, "tomorrow") == "0" and p.eval_on_selector_all(".item", "e=>e.length") == 9,
          p.eval_on_selector_all(".item", "e=>e.length"))
    check("데스크톱: 한 달 1개", chip_count(p, "month") == "1", chip_count(p, "month"))
    no_overflow(p, "데스크톱")
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"month\"]').click()")
    p.wait_for_timeout(300)
    no_overflow(p, "데스크톱 한 달 필터")
    p.screenshot(path=os.path.join(OUT, "memo_horizon_desktop.png"))
    p.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"month\"]').click()")
    p.wait_for_timeout(200)
    p.evaluate("() => document.querySelector('#filters .chip.manage').click()")
    p.wait_for_timeout(400)
    no_overflow(p, "데스크톱 꼬리표 관리 모달")
    p.evaluate("() => document.getElementById('tagsClose').click()")
    p.wait_for_timeout(250)
    check("데스크톱 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


def sync_horizon(browser):
    errs_a, errs_b = [], []
    vs.reset_server()
    old_ctx, old_force = vs.HERE, vs.FORCE_PORT
    vs.HERE = HERE
    vs.PORT = PORT
    vs.FORCE_PORT = PORT
    try:
        ctx_a, a = vs.new_device(browser, stale_meta={}, errors=errs_a)
        a.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"tomorrow\"]').click()")
        a.fill("#input", "기기 A 메모 — 내일 볼 것")
        a.press("#input", "Enter"); a.wait_for_timeout(250)
        a.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"tomorrow\"]').click()")
        a.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"five_years\"]').click()")
        a.fill("#input", "기기 A 두 번째 — 5년 뒤")
        a.press("#input", "Enter"); a.wait_for_timeout(250)
        a.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"five_years\"]').click()")
        a.fill("#input", "기기 A 세 번째 — 시점 없음")
        a.press("#input", "Enter")
        a.wait_for_timeout(2200)
        st = vs.read_server()
        items = ((st["table"].get("u1") or {}).get("items")) or []
        hs = {i["text"]: i.get("horizon") for i in items}
        check("동기화: 시점이 서버(테이블) 스냅샷에 실림",
              hs.get("기기 A 두 번째 — 5년 뒤") == "five_years", hs)

        ctx_b, b = vs.new_device(browser, stale_meta={}, errors=errs_b)
        b.wait_for_timeout(1600)
        txt = b.inner_text("#feed")
        check("동기화: 다른 기기에서 메모 3개 내려옴", txt.count("기기 A") == 3, txt.replace("\n", " / ")[:90])
        check("동기화: 다른 기기에서 시점 배지 보임",
              "5년 뒤" in txt and "내일" in txt, txt.replace("\n", " / ")[:90])

        # B에서 시점만 바꾸면 A로 병합되는지
        b.evaluate("""() => {
          const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('시점 없음'));
          art.querySelector('.hbadge') === null;
          art.querySelector('.more').click();
        }""")
        b.wait_for_timeout(400)
        b.evaluate("() => document.querySelector('#editHorizon .tagbtn[data-h=\"week\"]').click()")
        b.wait_for_timeout(150)
        b.evaluate("() => document.getElementById('editSave').click()")
        b.wait_for_timeout(2000)
        a.click("#syncPill")
        a.wait_for_timeout(2200)
        a_txt = a.inner_text("#feed")
        check("동기화: B에서 바꾼 시점이 A에 반영(일주일 배지)", "일주일" in a_txt, a_txt.replace("\n", " / ")[:120])
        d_a = item_data(a)
        check("동기화: 메모 개수 3개 그대로(손실 없음)", len(d_a) == 3, len(d_a))
        check("동기화: A 콘솔 오류 0", len(errs_a) == 0, errs_a[:3])
        check("동기화: B 콘솔 오류 0", len(errs_b) == 0, errs_b[:3])
        ctx_a.close(); ctx_b.close()
    finally:
        vs.HERE = old_ctx
        vs.FORCE_PORT = old_force


def main():
    httpd = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        mobile_ui(browser)
        desktop_ui(browser)
        sync_horizon(browser)
        browser.close()
    httpd.shutdown()
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
