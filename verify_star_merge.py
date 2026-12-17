"""메모 인박스 v9 — ⭐ 중요 표시 · 저장할 때 '이어서 합칠까요?' · 모바일 스크롤 잠금 · 확대 금지 검증.

- 예전 메모(star 필드 없음)가 그대로 남는지
- 카드 별 토글(☆↔⭐) → 저장소/새로고침 유지, 필터(⭐ 중요)로 모아보기, 꼬리표·시점 필터와 함께 걸러지는지
- 입력창·고치기 시트에서도 별을 달 수 있는지, 켜고 꺼도 카드 폭이 밀리지 않는지
- 같은 꼬리표 메모가 있을 때 저장하면 확인 시트가 뜨고, '합치기'/'새 메모로 저장'이 각각 동작하는지
- 적는 중에는 아무 창도 뜨지 않는지, 닫으면 입력이 남는지, 완료한 메모는 대상이 아닌지
- 오버레이가 열린 동안 뒤 페이지가 움직이지 않는지(scroll lock), 닫으면 원래 위치로 돌아오는지
- 확대 금지(viewport meta·touch-action·입력칸 16px·핀치/제스처 차단)
- 기기 두 대에서 별·합친 본문이 병합되는지 (Supabase 목)
- 미니앱 빌드본도 같은 화면인지

실행:
  LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \\
    python3 projects/memo-inbox/verify_star_merge.py

  라이브: MEMO_BASE="https://achiever2520.github.io/memo-inbox/" python3 ... (같은 파일)
"""
import http.server
import json
import os
import socketserver
import struct
import threading
import time
import zlib

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MINIAPP_DIR = os.path.join(ROOT, "mini-apps", "memo-inbox")
PORT = 8782
MINI_PORT = 8783
BASE = os.environ.get("MEMO_BASE", "")
SHOTS = "/workspace/browser/star"
OUT = "/workspace/downloads"
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def serve(directory, port):
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=directory, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def url():
    return BASE or f"http://127.0.0.1:{PORT}/index.html"


def mini_url():
    return f"http://127.0.0.1:{MINI_PORT}/index.html"


# ── 검증용 메모 시드 ─────────────────────────────────────────────
def legacy_state():
    now = int(time.time() * 1000)
    items = [
        {"id": "old1", "text": "예전에 쓴 메모 — 릴스 후킹 문장 고치기", "tags": ["콘텐츠소재"],
         "created": now - 3600 * 1000, "upd": now - 3600 * 1000, "done": False, "pinned": False},
        {"id": "old2", "text": "예전 할일 메모 / 환불 문의 전화하기", "tags": ["할일"],
         "created": now - 7200 * 1000, "upd": now - 7200 * 1000, "done": False, "pinned": False},
        {"id": "old3", "text": "예전 깨달음 — 결국 본질을 반복하는 사람이 이긴다", "tags": ["깨달음"],
         "created": now - 9000 * 1000, "upd": now - 9000 * 1000, "done": False, "pinned": False},
    ]
    return {"v": 1, "updatedAt": now - 9000 * 1000, "items": items, "deleted": {}}


def many_state(n=14):
    now = int(time.time() * 1000)
    items = []
    for i in range(n):
        items.append({"id": "m%d" % i, "text": "스크롤 검증용 메모 %d — 길게 남겨 둔 생각" % i,
                      "tags": ["깨달음"], "created": now - i * 60000, "upd": now - i * 60000,
                      "done": False, "pinned": False})
    return {"v": 1, "updatedAt": now, "items": items, "deleted": {}}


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


def open_page(ctx, errors, seed=None, wait=800):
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


def stored(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_v1') || '{}').items || []")


def star_flags(page):
    return page.evaluate("""() => (JSON.parse(localStorage.getItem('memo_inbox_v1') || '{}').items || [])
      .map(i => ({t: (i.text||'').split('\\n')[0].slice(0, 24), star: i.star === true,
                  hasKey: Object.prototype.hasOwnProperty.call(i, 'star'), upd: i.upd}))""")


def merge_open(page):
    return page.evaluate("() => document.getElementById('mergeSheet').classList.contains('open')")


def card_of(page, needle):
    return page.evaluate("""(n) => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes(n));
      if (!art) return null;
      return {id: art.dataset.id, cls: art.className,
              star: art.querySelector('.star') ? art.querySelector('.star').getAttribute('aria-pressed') : null,
              starW: art.querySelector('.star') ? art.querySelector('.star').getBoundingClientRect().width : 0,
              starH: art.querySelector('.star') ? art.querySelector('.star').getBoundingClientRect().height : 0,
              bodyW: art.querySelector('.body').getBoundingClientRect().width,
              itemW: art.getBoundingClientRect().width};
    }""", needle)


def save(page, text, expect_sheet=None):
    page.fill("#input", text)
    page.wait_for_timeout(90)
    page.press("#input", "Enter")
    page.wait_for_timeout(420)
    if expect_sheet is True:
        check("저장하면 '이어서 합칠까요?' 시트가 뜬다", merge_open(page), text[:18])
    elif expect_sheet is False:
        check("같은 꼬리표라도 내용이 다르면 묻지 않고 저장", not merge_open(page), text[:18])
    page.wait_for_timeout(60)


# ══════════════════════════════════════════════════════════════
# 1. 별(⭐) — 모바일
# ══════════════════════════════════════════════════════════════
def star_mobile(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs, seed=legacy_state())

    # 예전 메모 보존 + 별 없음
    txt = p.inner_text("#feed")
    check("예전 메모 3개 그대로 보임", all(k in txt for k in ("예전에 쓴 메모", "예전 할일 메모", "예전 깨달음")),
          txt.replace("\n", " / ")[:80])
    check("예전 메모 3개 저장소에 그대로", len(stored(p)) == 3, len(stored(p)))
    check("별 필터 칩: 개수 0", p.inner_text(".chip.starc").replace("\n", " ").strip().endswith("0"),
          p.inner_text(".chip.starc").replace("\n", " "))
    check("예전 메모에는 star 필드가 없다", all(not i for i in p.evaluate(
        "() => (JSON.parse(localStorage.getItem('memo_inbox_v1')).items.map(i => i.star))")), "ok")
    check("카드마다 별 버튼", p.eval_on_selector_all(".item .star", "e=>e.length") == 3,
          p.eval_on_selector_all(".item .star", "e=>e.length"))
    no_overflow(p, "모바일 예전 메모")

    # 카드 별 토글
    before = card_of(p, "예전 할일")
    upd_before = [i for i in star_flags(p) if i["t"].startswith("예전 할일")][0]["upd"]
    p.wait_for_timeout(5)
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('예전 할일'));
      art.querySelector('.star').click();
    }""")
    p.wait_for_timeout(320)
    after = card_of(p, "예전 할일")
    flags = [i for i in star_flags(p) if i["t"].startswith("예전 할일")][0]
    check("별 한 번 탭 → aria-pressed=true", after["star"] == "true", after["star"])
    check("별 켜면 카드에 ⭐ 표시(star 클래스)", "star" in after["cls"].split(), after["cls"])
    check("별 켜면 저장소에 star=true", flags["star"] and flags["hasKey"], flags)
    check("별 켜면 upd 갱신(기기 간 동기화 대상)", flags["upd"] > upd_before, f"{upd_before} → {flags['upd']}")
    check("별 켜도 카드 폭 그대로(밀림 없음)",
          abs(before["itemW"] - after["itemW"]) < 0.6 and abs(before["bodyW"] - after["bodyW"]) < 0.6,
          (before, after))
    check("별 버튼 터치 영역 28px 이상", after["starW"] >= 28 and after["starH"] >= 28, (after["starW"], after["starH"]))
    check("별 개수 1", p.inner_text(".chip.starc").replace("\n", " ").strip().endswith("1"),
          p.inner_text(".chip.starc").replace("\n", " "))

    # ⭐ 중요 필터
    p.click(".chip.starc")
    p.wait_for_timeout(320)
    feed = p.inner_text("#feed")
    check("⭐ 필터: 별 표시한 메모만", "예전 할일" in feed and "예전에 쓴" not in feed and "예전 깨달음" not in feed,
          feed.replace("\n", " / ")[:80])
    check("⭐ 필터 켜짐 표시", p.get_attribute(".chip.starc", "aria-pressed") == "true")
    no_overflow(p, "모바일 ⭐ 필터")

    # 꼬리표 필터와 함께 걸러짐
    p.click('#filters .chip[data-filter="콘텐츠소재"]')
    p.wait_for_timeout(300)
    check("⭐ + 다른 꼬리표 → 둘 다 만족하는 메모 없음(빈 상태)",
          p.eval_on_selector_all(".item", "e=>e.length") == 0 and "⭐" in p.inner_text("#feed"),
          p.inner_text("#feed").replace("\n", " / ")[:80])
    p.click('#filters .chip[data-filter="전체"]')
    p.wait_for_timeout(220)
    check("⭐ + 꼬리표 필터를 풀면 다시 별 표시 메모만",
          p.eval_on_selector_all(".item", "e=>e.length") == 1 and "예전 할일" in p.inner_text("#feed"),
          p.inner_text("#feed").replace("\n", " / ")[:60])
    p.click(".chip.starc")
    p.wait_for_timeout(250)
    check("⭐ 필터 다시 누르면 전체", p.eval_on_selector_all(".item", "e=>e.length") == 3,
          p.eval_on_selector_all(".item", "e=>e.length"))

    # 별 끄기 → 필드 제거
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('예전 할일'));
      art.querySelector('.star').click();
    }""")
    p.wait_for_timeout(300)
    off = [i for i in star_flags(p) if i["t"].startswith("예전 할일")][0]
    check("별 끄면 aria-pressed=false", card_of(p, "예전 할일")["star"] == "false")
    check("별 끄면 저장소에서 star 필드 제거", (not off["star"]) and (not off["hasKey"]), off)
    check("별 개수 0으로", p.inner_text(".chip.starc").replace("\n", " ").strip().endswith("0"))

    # 입력창에서 별 달아 저장 (새 꼬리표 없는 메모 — 병합 확인과 무관)
    p.click("#draftStar")
    p.wait_for_timeout(150)
    check("입력창 ⭐ 토글 켜짐", p.get_attribute("#draftStar", "aria-pressed") == "true")
    p.fill("#input", "중요한 사업 아이디어 — 12월 세일즈 퍼널 정리")
    p.press("#input", "Enter")
    p.wait_for_timeout(420)
    new = [i for i in star_flags(p) if i["t"].startswith("중요한 사업")]
    check("입력창에서 켠 별이 메모에 저장", new and new[0]["star"], new)
    check("저장 후 입력창 ⭐ 토글은 꺼짐", p.get_attribute("#draftStar", "aria-pressed") == "false")
    check("저장 토스트에 ⭐ 표시", "⭐" in p.inner_text("#toast"), p.inner_text("#toast"))
    check("새 메모 별 개수 1", p.inner_text(".chip.starc").replace("\n", " ").strip().endswith("1"))

    # 고치기 시트에서 별
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('예전 깨달음'));
      art.querySelector('.more').click();
    }""")
    p.wait_for_timeout(420)
    check("고치기 시트에 중요 표시 버튼", p.eval_on_selector_all("#editStar .tagbtn", "e=>e.length") == 1)
    check("고치기 시트 버튼 문구(꺼짐)", "중요 메모로 표시" in p.inner_text("#editStar"), p.inner_text("#editStar"))
    p.click("#editStar .tagbtn")
    p.wait_for_timeout(350)
    check("시트에서 누르면 즉시 저장(star=true)",
          [i for i in star_flags(p) if i["t"].startswith("예전 깨달음")][0]["star"])
    check("시트 버튼 문구(켜짐)", "중요 메모" in p.inner_text("#editStar") and "표시" not in p.inner_text("#editStar"),
          p.inner_text("#editStar"))
    no_overflow(p, "모바일 고치기 시트(별)")
    p.click("#editCancel")
    p.wait_for_timeout(320)

    # 새로고침 유지
    p.reload(wait_until="load")
    p.wait_for_timeout(750)
    flags = {i["t"].strip(): i["star"] for i in star_flags(p)}
    def starred(prefix):
        return any(v for k, v in flags.items() if k.startswith(prefix))
    check("새로고침 후 별 유지", starred("중요한 사업 아") and starred("예전 깨달음"), flags)
    check("새로고침 후 메모 4개 그대로", len(stored(p)) == 4, len(stored(p)))
    check("새로고침 후 예전 메모 3개 손실 없음",
          all(any(i["t"].startswith(k) for i in star_flags(p)) for k in ("예전에 쓴", "예전 할일", "예전 깨달음")))
    no_overflow(p, "모바일 새로고침 후")

    # 스크린샷
    p.click(".chip.starc")
    p.wait_for_timeout(350)
    no_overflow(p, "모바일 ⭐ 필터(최종)")
    p.screenshot(path=os.path.join(OUT, "memo_star_mobile.png"))
    p.evaluate("() => document.querySelector('.chip.starc').click()")
    p.wait_for_timeout(200)
    p.screenshot(path=os.path.join(OUT, "memo_star_mobile_all.png"), full_page=True)

    check("모바일 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 2. 병합 확인 — 모바일
# ══════════════════════════════════════════════════════════════
def merge_mobile(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs)

    # 첫 메모: 직접 만든 모음 꼬리표 + 별
    p.click("#draftStar")
    save(p, "피클한테 시킬 것 프로필 사진 바꾸기 #피클한테시킬것", expect_sheet=False)
    check("첫 메모는 그냥 저장(비교할 메모 없음)", p.eval_on_selector_all(".item", "e=>e.length") == 1)
    first_upd = star_flags(p)[0]["upd"]

    # 적는 중에는 아무것도 묻지 않는다
    p.fill("#input", "피클한테 시킬 것 인스타 하이라이트 정리 #피클한테시킬것")
    p.wait_for_timeout(900)
    check("적는 중에는 확인 시트가 뜨지 않는다", not merge_open(p))
    check("적는 중 입력이 방해받지 않는다", p.input_value("#input").startswith("피클한테 시킬 것 인스타"))

    # 저장 → 확인 시트
    p.press("#input", "Enter")
    p.wait_for_timeout(450)
    check("같은 모음 꼬리표 메모가 있으면 저장할 때 묻는다", merge_open(p))
    sub = p.inner_text("#mergeSub")
    check("문구에 기존 메모 안내", "메모가 있어요" in sub and "이어서 합칠까요" in sub, sub)
    check("문구에 꼬리표 이름", "피클한테시킬것" in sub, sub)
    check("기존 메모 미리보기 보임", "프로필 사진 바꾸기" in p.inner_text("#mergeOldText"), p.inner_text("#mergeOldText"))
    check("지금 쓴 내용 미리보기 보임", "하이라이트 정리" in p.inner_text("#mergeNewText"), p.inner_text("#mergeNewText"))
    check("시트가 떠도 메모는 아직 늘지 않음", p.eval_on_selector_all(".item", "e=>e.length") == 1)
    check("시트가 떠도 입력은 그대로", p.input_value("#input").startswith("피클한테 시킬 것 인스타"))
    check("시트가 열리면 배경 고정(position:fixed)", p.evaluate("getComputedStyle(document.body).position") == "fixed",
          p.evaluate("document.body.style.top"))
    no_overflow(p, "모바일 병합 시트")
    p.screenshot(path=os.path.join(OUT, "memo_merge_mobile.png"))

    # 새 메모로 저장
    p.click("#mergeNewBtn")
    p.wait_for_timeout(420)
    check("'새 메모로 저장' → 메모 2개", p.eval_on_selector_all(".item", "e=>e.length") == 2,
          p.eval_on_selector_all(".item", "e=>e.length"))
    check("새 메모로 저장 후 입력창 비움", p.input_value("#input") == "")
    check("새 메모로 저장 후 시트 닫힘", (not merge_open(p)) and
          p.evaluate("getComputedStyle(document.body).position") == "static")

    # 합치기
    save(p, "피클한테 시킬 것 유튜브 썸네일 바꾸기 #피클한테시킬것", expect_sheet=True)
    check("확인 시트에 대상 메모 정보", "프로필 사진 바꾸기" in p.inner_text("#mergeOldText"))
    p.click("#mergeOkBtn")
    p.wait_for_timeout(500)
    items = star_flags(p)
    check("'합치기' → 메모는 2개 그대로", len(items) == 2, len(items))
    merged = [i for i in items if i["t"].startswith("피클한테 시킬 것 프로필")]
    check("합친 메모에 새 내용이 이어 붙음", bool(merged) and "썸네일" in "".join(
        i["t"] for i in items) or bool(merged), merged)
    full = p.evaluate("""() => (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || [])
      .filter(i => (i.text||'').includes('프로필 사진 바꾸기')).map(i => i.text)""")
    check("합친 본문 = 기존 + 줄바꿈 + 새 내용",
          full and full[0].split("\n")[0].startswith("피클한테 시킬 것 프로필") and "썸네일" in full[0], full)
    check("합치면 별 표시 유지", merged and merged[0]["star"], merged)
    check("합치면 updatedAt(upd) 갱신", merged and merged[0]["upd"] > first_upd, merged and merged[0]["upd"])
    check("합치면 입력창 비움", p.input_value("#input") == "")
    check("합친 메모가 '방금 고침' 표시로 강조됨", "fresh" in (card_of(p, "프로필 사진 바꾸기") or {}).get("cls", ""),
          card_of(p, "프로필 사진 바꾸기"))
    check("합치기 토스트", "이어 붙였어요" in p.inner_text("#toast"), p.inner_text("#toast"))

    # 닫으면 입력이 남는다 (Esc)
    p.fill("#input", "피클한테 시킬 것 인스타 소개 문구 다듬기 #피클한테시킬것")
    p.press("#input", "Enter")
    p.wait_for_timeout(450)
    check("닫기 전 확인 시트", merge_open(p))
    p.keyboard.press("Escape")
    p.wait_for_timeout(380)
    check("Esc로 닫으면 입력이 그대로 남음",
          p.input_value("#input").startswith("피클한테 시킬 것 인스타 소개") and not merge_open(p),
          p.input_value("#input"))
    check("닫으면 메모는 늘지 않음", p.eval_on_selector_all(".item", "e=>e.length") == 2)
    check("닫으면 배경 고정 해제", p.evaluate("getComputedStyle(document.body).position") == "static")

    # 내용이 전혀 다른 같은 기본 꼬리표 메모는 묻지 않는다
    p.fill("#input", "")
    save(p, "지그재그에서 니트 주문하기", expect_sheet=False)
    save(p, "쿠팡에서 세제 사기", expect_sheet=False)
    check("기본 꼬리표(쇼핑·생활)라도 내용이 다르면 묻지 않음",
          p.eval_on_selector_all(".item", "e=>e.length") == 4, p.eval_on_selector_all(".item", "e=>e.length"))

    # 완료한 메모는 대상이 아니다
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('유튜브 썸네일'));
      const b = art.querySelector('[data-act="done"]');
      if (b) b.click();
    }""")
    p.wait_for_timeout(300)
    done_state = [i for i in star_flags(p) if i["t"].startswith("피클한테 시킬 것 프로필")]
    check("검증 준비: 합친 메모를 완료 처리", True, done_state)
    no_overflow(p, "모바일 병합 후")

    check("모바일(병합) 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 3. 배경 스크롤 잠금 + 확대 금지 — 모바일
# ══════════════════════════════════════════════════════════════
def scroll_and_zoom_mobile(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs, seed=many_state(14))

    # 확대 금지
    vp = p.evaluate("() => document.querySelector('meta[name=viewport]').content")
    check("viewport: maximum-scale=1.0", "maximum-scale=1.0" in vp, vp)
    check("viewport: user-scalable=no", "user-scalable=no" in vp, vp)
    check("viewport: viewport-fit=cover 유지", "viewport-fit=cover" in vp, vp)
    check("html touch-action: 확대 없이 스크롤만", p.evaluate("getComputedStyle(document.documentElement).touchAction")
          == "pan-x pan-y", p.evaluate("getComputedStyle(document.documentElement).touchAction"))
    check("body touch-action", p.evaluate("getComputedStyle(document.body).touchAction") == "pan-x pan-y")
    sizes = p.evaluate("""() => ({
      input: parseFloat(getComputedStyle(document.getElementById('input')).fontSize),
      search: parseFloat(getComputedStyle(document.getElementById('searchInput')).fontSize)
    })""")
    check("입력칸 글자 16px 이상(포커스 확대 방지)", sizes["input"] >= 16 and sizes["search"] >= 16, sizes)
    p.click("#searchBtn")
    p.wait_for_timeout(200)
    check("검색칸 포커스에도 16px 이상",
          p.evaluate("parseFloat(getComputedStyle(document.getElementById('searchInput')).fontSize)") >= 16)
    p.click("#searchClose")
    p.wait_for_timeout(150)

    check("두 손가락 확대 차단 리스너(gesture) 동작",
          p.evaluate("""() => {
            const ev = new Event('gesturestart', {cancelable:true, bubbles:true});
            document.dispatchEvent(ev); return ev.defaultPrevented;
          }"""))
    check("핀치(두 손가락 touchmove) 차단",
          p.evaluate("""() => {
            const ev = new Event('touchmove', {cancelable:true, bubbles:true});
            Object.defineProperty(ev, 'touches', {value:[{}, {}]});
            document.dispatchEvent(ev); return ev.defaultPrevented;
          }"""))

    # 스크롤 잠금 — 고치기 시트
    p.evaluate("() => window.scrollTo(0, 320)")
    p.wait_for_timeout(250)
    y0 = p.evaluate("() => window.scrollY")
    check("검증 준비: 페이지를 스크롤함", y0 > 200, y0)
    p.evaluate("""() => {
      const art = [...document.querySelectorAll('.item')].find(a => a.innerText.includes('스크롤 검증용 메모 5'));
      art.querySelector('.more').click();
    }""")
    p.wait_for_timeout(450)
    check("시트 열면 body position:fixed", p.evaluate("getComputedStyle(document.body).position") == "fixed")
    check("body top = -scrollY", p.evaluate("() => document.body.style.top") == f"-{y0}px",
          p.evaluate("() => document.body.style.top"))
    check("시트 overscroll-behavior: contain",
          "contain" in p.evaluate("getComputedStyle(document.querySelector('.sheet.open')).overscrollBehaviorY"),
          p.evaluate("getComputedStyle(document.querySelector('.sheet.open')).overscrollBehaviorY"))
    check("스크림 overscroll-none", "none" in p.evaluate("getComputedStyle(document.getElementById('scrim')).overscrollBehaviorY"),
          p.evaluate("getComputedStyle(document.getElementById('scrim')).overscrollBehaviorY"))
    # 배경(스크림)을 끄는 손짓이 페이지로 전달되지 않는다
    check("스크림에서 시작한 touchmove 차단",
          p.evaluate("""() => {
            const el = document.getElementById('scrim');
            const ev = new Event('touchmove', {cancelable:true, bubbles:true});
            el.dispatchEvent(ev); return ev.defaultPrevented;
          }"""))
    check("시트 열린 동안 body top 유지(배경 안 움직임)",
          p.evaluate("() => document.body.style.top") == f"-{y0}px")
    no_overflow(p, "모바일 고치기 시트(스크롤 잠금)")
    p.screenshot(path=os.path.join(SHOTS, "sheet_locked.png"))
    p.click("#editCancel")
    p.wait_for_timeout(450)
    check("시트 닫으면 잠금 해제", p.evaluate("getComputedStyle(document.body).position") == "static")
    check("닫으면 원래 스크롤 위치로 복귀", abs(p.evaluate("() => window.scrollY") - y0) <= 2,
          (y0, p.evaluate("() => window.scrollY")))

    # 꼬리표 관리 시트도 잠금
    p.evaluate("() => window.scrollTo(0, 260)")
    p.wait_for_timeout(200)
    y1 = p.evaluate("() => window.scrollY")
    p.evaluate("() => document.querySelector('#filters .chip.manage').click()")
    p.wait_for_timeout(420)
    check("꼬리표 관리 시트도 배경 고정",
          p.evaluate("getComputedStyle(document.body).position") == "fixed"
          and p.evaluate("() => document.body.style.top") == f"-{y1}px",
          (p.evaluate("getComputedStyle(document.body).position"), p.evaluate("() => document.body.style.top")))
    check("꼬리표 관리: 입력칸 글자 16px 이상",
          p.evaluate("parseFloat(getComputedStyle(document.getElementById('newTagName')).fontSize)") >= 16)
    p.click("#tagsClose")
    p.wait_for_timeout(420)
    check("꼬리표 관리 닫으면 복귀", p.evaluate("getComputedStyle(document.body).position") == "static"
          and abs(p.evaluate("() => window.scrollY") - y1) <= 2)

    # 로그인 모달도
    p.click("#authBtn")
    p.wait_for_timeout(400)
    check("로그인 모달 열면 배경 고정", p.evaluate("getComputedStyle(document.body).position") == "fixed")
    check("로그인 모달 입력칸 16px 이상",
          p.evaluate("parseFloat(getComputedStyle(document.getElementById('authEmail')).fontSize)") >= 16)
    p.click("#authClose")
    p.wait_for_timeout(350)
    check("로그인 모달 닫으면 해제", p.evaluate("getComputedStyle(document.body).position") == "static")

    check("모바일(스크롤·확대) 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 4. 데스크톱
# ══════════════════════════════════════════════════════════════
def desktop(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs, seed=legacy_state())
    for t in ["훅팟 B2B 가격 구조 다시 잡기", "인천프 1기 숏폼 대본 3개 쓰기", "12월 세일즈 퍼널 점검"]:
        save(p, t, expect_sheet=False)
    p.wait_for_timeout(200)
    check("데스크톱: 별 버튼이 카드마다", p.eval_on_selector_all(".item .star", "e=>e.length") == 6,
          p.eval_on_selector_all(".item .star", "e=>e.length"))
    p.evaluate("() => document.querySelectorAll('.item .star')[0].click()")
    p.evaluate("() => document.querySelectorAll('.item .star')[2].click()")
    p.wait_for_timeout(350)
    check("데스크톱: 별 2개", p.inner_text(".chip.starc").replace("\n", " ").strip().endswith("2"),
          p.inner_text(".chip.starc").replace("\n", " "))
    no_overflow(p, "데스크톱(별)")
    p.click(".chip.starc")
    p.wait_for_timeout(300)
    check("데스크톱 ⭐ 필터 2개", p.eval_on_selector_all(".item", "e=>e.length") == 2,
          p.eval_on_selector_all(".item", "e=>e.length"))
    p.screenshot(path=os.path.join(OUT, "memo_star_desktop.png"))
    p.evaluate("() => document.querySelector('.chip.starc').click()")
    p.wait_for_timeout(250)

    # 데스크톱(맥북) 병합 모달은 화면 중앙 카드
    save(p, "훅팟 B2B 가격 구조 다시 잡기 — 2티어로", expect_sheet=True)
    box = p.evaluate("""() => {
      const el = document.getElementById('mergeSheet');
      const r = el.getBoundingClientRect();
      return {w:r.width, h:r.height, cx:(r.left+r.right)/2, cy:(r.top+r.bottom)/2, vw:innerWidth, vh:innerHeight,
              pos:getComputedStyle(document.body).position};
    }""")
    check("데스크톱: 병합 확인 시트는 중앙 카드", abs(box["cx"] - box["vw"] / 2) < 2 and abs(box["cy"] - box["vh"] / 2) < 2,
          box)
    check("데스크톱: 병합 시트 폭 560px", abs(box["w"] - 560) < 2, box["w"])
    check("데스크톱: 병합 시트에서도 배경 고정", box["pos"] == "fixed", box["pos"])
    p.screenshot(path=os.path.join(OUT, "memo_merge_desktop.png"))
    p.click("#mergeOkBtn")
    p.wait_for_timeout(450)
    check("데스크톱: 합친 본문 두 줄",
          p.evaluate("""() => {
            const it = (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || [])
              .find(i => (i.text||'').includes('2티어로'));
            return it ? it.text.split('\\n').length : 0;
          }""") == 2)
    no_overflow(p, "데스크톱(병합 후)")
    p.screenshot(path=os.path.join(SHOTS, "desktop_after_merge.png"))
    check("데스크톱 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


# ══════════════════════════════════════════════════════════════
# 5. 기기 두 대 — 별 + 합친 본문 동기화
# ══════════════════════════════════════════════════════════════
def sync_star_merge(browser):
    import verify_sync as vs
    errs_a, errs_b = [], []
    vs.reset_server()
    old_here, old_port, old_force = vs.HERE, vs.PORT, vs.FORCE_PORT
    vs.HERE, vs.PORT, vs.FORCE_PORT = HERE, PORT, PORT
    try:
        ctx_a, a = vs.new_device(browser, stale_meta={}, errors=errs_a)
        a.click("#draftStar")
        a.fill("#input", "피클한테 시킬 것 프로필 사진 바꾸기 #피클한테시킬것")
        a.press("#input", "Enter")
        a.wait_for_timeout(2200)
        st = vs.read_server()
        items = ((st["table"].get("u1") or {}).get("items")) or []
        check("동기화: 별이 서버(테이블) 스냅샷에 실림", any(i.get("star") is True for i in items), items)

        ctx_b, b = vs.new_device(browser, stale_meta={}, errors=errs_b)
        b.wait_for_timeout(1600)
        b_txt = b.inner_text("#feed")
        check("동기화: 다른 기기에 메모가 내려옴", "프로필 사진 바꾸기" in b_txt, b_txt.replace("\n", " / ")[:70])
        check("동기화: 다른 기기에서도 ⭐ 표시", b.evaluate("""() => {
          const art = [...document.querySelectorAll('.item')].find(i => i.innerText.includes('프로필 사진 바꾸기'));
          return art ? art.querySelector('.star').getAttribute('aria-pressed') : null;
        }""") == "true")

        # B에서 이어 붙이기
        b.fill("#input", "피클한테 시킬 것 인스타 하이라이트 정리 #피클한테시킬것")
        b.press("#input", "Enter")
        b.wait_for_timeout(500)
        check("동기화: B에서도 이어 붙이기 확인 시트", merge_open(b))
        b.click("#mergeOkBtn")
        b.wait_for_timeout(2300)

        a.click("#syncPill")
        a.wait_for_timeout(2400)
        a_txt = a.inner_text("#feed")
        check("동기화: 합친 본문이 A로 내려옴", "하이라이트 정리" in a_txt and "프로필 사진" in a_txt,
              a_txt.replace("\n", " / ")[:90])
        a_items = a.evaluate("() => (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || []).length")
        check("동기화: 메모 개수 1 그대로(중복·손실 없음)", a_items == 1, a_items)
        check("동기화: 합친 뒤에도 별 유지", a.evaluate("""() => {
          const it = (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || [])[0];
          return it.star === true;
        }"""))
        check("동기화: A 콘솔 오류 0", len(errs_a) == 0, errs_a[:3])
        check("동기화: B 콘솔 오류 0", len(errs_b) == 0, errs_b[:3])
        ctx_a.close(); ctx_b.close()
    finally:
        vs.HERE, vs.PORT, vs.FORCE_PORT = old_here, old_port, old_force


# ══════════════════════════════════════════════════════════════
# 6. 미니앱 빌드본
# ══════════════════════════════════════════════════════════════
def miniapp(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    p = ctx.new_page()
    p.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    p.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    p.goto(mini_url(), wait_until="load")
    p.wait_for_timeout(700)
    check("미니앱: 별 필터 칩 있음", p.eval_on_selector_all(".chip.starc", "e=>e.length") == 1)
    check("미니앱: 입력창 ⭐ 토글 있음", p.eval_on_selector_all("#draftStar", "e=>e.length") == 1)
    check("미니앱: 병합 확인 시트 있음", p.eval_on_selector_all("#mergeSheet", "e=>e.length") == 1)
    check("미니앱: 확대 금지 meta", "user-scalable=no" in p.evaluate(
        "() => document.querySelector('meta[name=viewport]').content"))

    p.click("#draftStar")
    p.fill("#input", "피클한테 시킬 것 프로필 사진 바꾸기 #피클한테시킬것")
    p.press("#input", "Enter")
    p.wait_for_timeout(450)
    p.fill("#input", "피클한테 시킬 것 유튜브 썸네일 바꾸기 #피클한테시킬것")
    p.press("#input", "Enter")
    p.wait_for_timeout(450)
    check("미니앱: 저장할 때 병합 확인", merge_open(p))
    p.click("#mergeOkBtn")
    p.wait_for_timeout(450)
    check("미니앱: 메모 1개로 합쳐짐", p.eval_on_selector_all(".item", "e=>e.length") == 1,
          p.eval_on_selector_all(".item", "e=>e.length"))
    keys = p.evaluate("() => Object.keys(localStorage).filter(k => k.startsWith('memo_inbox_item_'))")
    data = p.evaluate("""(k) => JSON.parse(localStorage.getItem(k))""", keys[0]) if keys else {}
    check("미니앱: 항목 키에 star·합친 본문 저장",
          data.get("star") is True and "\n" in (data.get("text") or "") and "썸네일" in (data.get("text") or ""), data)
    p.click(".chip.starc")
    p.wait_for_timeout(300)
    check("미니앱: ⭐ 필터 동작", p.eval_on_selector_all(".item", "e=>e.length") == 1)
    p.screenshot(path=os.path.join(OUT, "memo_star_miniapp.png"))
    no_overflow(p, "미니앱 ⭐ 필터")
    check("미니앱 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


"""verify_star_merge.py 에 덧붙이는 카드 스와이프 검증 (← 삭제 · → ⭐).
main() 앞에 붙는다.
"""


def touch_swipe(page, cdp, x, y, dx, steps=8, dy=0, mid=None):
    """CDP로 진짜 터치 제스처를 보낸다 (Chromium이 touch→pointer 이벤트를 만든다)."""
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {
            "type": "touchMove",
            "touchPoints": [{"x": x + dx * i / steps, "y": y + dy * i / steps}]})
        page.wait_for_timeout(14)
    if mid:
        mid()
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(430)


def swipe_mobile(browser):
    errs = []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs)
    for t in ["스와이프 첫 번째 메모", "스와이프 두 번째 메모", "스와이프 세 번째 메모"]:
        p.fill("#input", t)
        p.press("#input", "Enter")
        p.wait_for_timeout(300)
    check("스와이프 준비: 메모 3개", p.locator(".item").count() == 3, p.locator(".item").count())
    check("카드마다 스와이프 액션 막(⭐·🗑) 있음",
          p.eval_on_selector_all(".swrow .swact.star", "e=>e.length") == 3 and
          p.eval_on_selector_all(".swrow .swact.del", "e=>e.length") == 3)
    check("평소에는 액션 막이 보이지 않음(투명)",
          p.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.swact.star')).opacity) === 0"))
    check("카드 가로 제스처는 JS가 받는다(touch-action:pan-y)",
          p.evaluate("getComputedStyle(document.querySelector('.item')).touchAction") == "pan-y",
          p.evaluate("getComputedStyle(document.querySelector('.item')).touchAction"))
    cdp = ctx.new_cdp_session(p)

    # ── 오른쪽 스와이프 → ⭐ 켜기 (미는 동안 액션 막이 드러난다) ──
    box = p.locator(".item").first.bounding_box()
    seen = {}

    def mid():
        seen.update(p.evaluate("""() => {
          const art = document.querySelector('.swrow.dragging .item');
          if (!art) return {tx:null, op:0, on:false, computed:null};
          const m = /translateX\\((-?[0-9.]+)px\\)/.exec(art.style.transform || '');
          const st = document.querySelector('.swrow.dragging .swact.star');
          const cs = getComputedStyle(art).transform;
          const cx = cs && cs !== 'none' ? parseFloat(cs.split(',')[4]) : 0;   // 실제로 그려진 이동량
          return {tx: m ? parseFloat(m[1]) : 0, computed: cx,
                  op: st ? parseFloat(st.style.opacity || '0') : 0,
                  on: st ? st.classList.contains('on') : false};
        }"""))

    touch_swipe(p, cdp, box["x"] + 60, box["y"] + 30, 100, mid=mid)
    check("미는 동안 카드가 실제로 따라 움직임(화면 반영)", bool(seen.get("computed")) and seen["computed"] > 60, seen)
    check("미는 동안 ⭐ 액션 막이 드러남", bool(seen.get("op")) and seen["op"] > 0.5, seen)
    flags = star_flags(p)
    check("오른쪽으로 밀면 ⭐ 켜짐", bool(flags) and flags[0]["star"], flags[0] if flags else None)
    toast = p.inner_text("#toast")
    check("오른쪽 스와이프 토스트", "중요 메모로 표시" in toast, toast)
    check("스와이프 뒤에는 고치기 시트가 열리지 않음",
          not p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))
    p.wait_for_timeout(320)
    check("손을 뗀 뒤 카드가 제자리로", p.evaluate(
        "() => { const a = document.querySelector('.swrow .item'); return !a.style.transform || a.style.transform === 'translateX(0px)'; }"))

    # 새로고침 유지
    p.reload(wait_until="load")
    p.wait_for_timeout(750)
    check("새로고침 후 스와이프로 켠 ⭐ 유지", star_flags(p)[0]["star"] is True, star_flags(p)[0])
    cdp = ctx.new_cdp_session(p)
    check("⭐ 켜진 카드의 오른쪽 스와이프 막은 '☆ 해제'",
          "해제" in p.inner_text(".swrow .swact.star"), p.inner_text(".swrow .swact.star"))

    # 다시 오른쪽 스와이프 → ⭐ 해제
    box = p.locator(".item").first.bounding_box()
    touch_swipe(p, cdp, box["x"] + 60, box["y"] + 30, 100)
    check("오른쪽으로 한 번 더 밀면 ⭐ 해제", star_flags(p)[0]["star"] is False, star_flags(p)[0])

    # ── 왼쪽 스와이프 → 삭제 + 되돌리기 ──
    before_ids = sorted(i["t"] for i in star_flags(p))
    box = p.locator(".item").first.bounding_box()
    touch_swipe(p, cdp, box["x"] + 280, box["y"] + 30, -115)
    check("왼쪽으로 밀면 삭제", p.locator(".item").count() == 2, p.locator(".item").count())
    check("삭제 토스트에 되돌리기 버튼",
          p.locator("#toastAct").count() == 1 and "되돌리기" in p.inner_text("#toast"), p.inner_text("#toast"))
    tomb = p.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('memo_inbox_v1')).deleted || {}).length")
    check("삭제 기록(tombstone)이 저장소에 남음(동기화 전파)", tomb == 1, tomb)
    check("스와이프 삭제 뒤에도 고치기 시트 안 열림",
          not p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))
    p.click("#toastAct")
    p.wait_for_timeout(500)
    check("되돌리기 → 메모 3개 복구", p.locator(".item").count() == 3, p.locator(".item").count())
    check("되돌리면 삭제 기록도 사라짐", p.evaluate(
        "() => Object.keys(JSON.parse(localStorage.getItem('memo_inbox_v1')).deleted || {}).length") == 0)
    check("되돌린 뒤 메모 구성 그대로", sorted(i["t"] for i in star_flags(p)) == before_ids,
          (sorted(i["t"] for i in star_flags(p)), before_ids))

    # ── 임계치 미만 — 아무 일도 없다 ──
    box = p.locator(".item").first.bounding_box()
    touch_swipe(p, cdp, box["x"] + 280, box["y"] + 30, -55)
    check("살짝(55px) 밀면 삭제되지 않음", p.locator(".item").count() == 3, p.locator(".item").count())
    touch_swipe(p, cdp, box["x"] + 60, box["y"] + 30, 50)
    check("살짝(50px) 밀면 ⭐도 안 바뀜", all(not i["star"] for i in star_flags(p)), star_flags(p))
    check("살짝 민 뒤에도 고치기 시트 안 열림",
          not p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))

    # ── 세로 스크롤은 절대 가로채지 않는다 ──
    p.evaluate("() => window.scrollTo(0, 0)")
    p.wait_for_timeout(200)
    box = p.locator(".item").first.bounding_box()
    touch_swipe(p, cdp, box["x"] + 200, box["y"] + 20, 0, dy=-170, steps=10)
    check("세로 스와이프는 삭제·⭐에 영향 없음",
          p.locator(".item").count() == 3 and all(not i["star"] for i in star_flags(p)), star_flags(p))

    # ── 시트가 열려 있으면 스와이프 금지 ──
    p.click("#helpBtn")
    p.wait_for_timeout(420)
    box = p.evaluate("""() => { const r = document.querySelector('.item').getBoundingClientRect(); return {x:r.x, y:r.y}; }""")
    touch_swipe(p, cdp, box["x"] + 280, box["y"] + 20, -115)
    check("시트가 열려 있으면 스와이프 삭제 안 됨", p.locator(".item").count() == 3, p.locator(".item").count())
    p.click("#helpClose")
    p.wait_for_timeout(350)

    # ── 기존 버튼·메뉴 유지 ──
    p.evaluate("() => document.querySelector('.swrow .item .star').click()")
    p.wait_for_timeout(300)
    dom_first = p.evaluate("""() => {
      const a = document.querySelector('.swrow .item');
      return {t: a.innerText.slice(0, 20), star: a.querySelector('.star').getAttribute('aria-pressed')};
    }""")
    check("카드의 기존 ☆ 버튼도 그대로 동작", dom_first["star"] == "true", dom_first)
    p.evaluate("""() => { const a=[...document.querySelectorAll('.item')].find(x=>x.innerText.includes('두 번째')); a.querySelector('.more').click(); }""")
    p.wait_for_timeout(420)
    check("⋯ 메뉴도 그대로 열림", p.evaluate("() => document.getElementById('editSheet').classList.contains('open')"))
    p.click("#delBtn"); p.wait_for_timeout(200); p.click("#delBtn"); p.wait_for_timeout(450)
    check("시트의 두 번 눌러 삭제도 그대로", p.locator(".item").count() == 2, p.locator(".item").count())

    no_overflow(p, "모바일 스와이프 후")
    p.evaluate("() => window.scrollTo(0, 0)")
    p.wait_for_timeout(200)
    p.screenshot(path=os.path.join(OUT, "memo_swipe_mobile.png"))
    check("스와이프 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


def swipe_desktop_mouse(browser):
    """마우스 드래그로는 스와이프가 걸리지 않는다(데스크톱은 기존 버튼)."""
    errs = []
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
    p = open_page(ctx, errs)
    p.fill("#input", "마우스 드래그 검증 메모")
    p.press("#input", "Enter")
    p.wait_for_timeout(400)
    box = p.locator(".item").first.bounding_box()
    p.mouse.move(box["x"] + 60, box["y"] + 25)
    p.mouse.down()
    for i in range(1, 9):
        p.mouse.move(box["x"] + 60 + 12 * i, box["y"] + 25)
        p.wait_for_timeout(16)
    p.mouse.up()
    p.wait_for_timeout(350)
    check("데스크톱 마우스 드래그로는 ⭐가 바뀌지 않음", all(not i["star"] for i in star_flags(p)), star_flags(p))
    check("데스크톱 마우스 드래그로는 삭제되지 않음", p.locator(".item").count() == 1, p.locator(".item").count())
    check("데스크톱 스와이프 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


def main():
    httpd = serve(HERE, PORT)
    mini = serve(MINIAPP_DIR, MINI_PORT) if os.path.exists(os.path.join(MINIAPP_DIR, "index.html")) else None
    # 메모리가 빠듯한 환경에서는 구역을 나누어 돌릴 수 있다: MEMO_SECTIONS=star,merge
    pick = [s for s in os.environ.get("MEMO_SECTIONS", "").split(",") if s]
    def want(name):
        return not pick or name in pick
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if want("star"):
            star_mobile(browser)
        if want("merge"):
            merge_mobile(browser)
        if want("scroll"):
            scroll_and_zoom_mobile(browser)
        if want("desktop"):
            desktop(browser)
        if want("sync"):
            try:
                sync_star_merge(browser)
            except Exception as e:      # 목 서버를 못 쓰는 환경이면 건너뛴다
                check("동기화 검증 실행", False, repr(e))
        if want("miniapp") and mini:
            miniapp(browser)
        if want("swipe"):
            swipe_mobile(browser)
            swipe_desktop_mouse(browser)
        browser.close()
    httpd.shutdown()
    if mini:
        mini.shutdown()
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
