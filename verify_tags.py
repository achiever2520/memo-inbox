"""메모 인박스 꼬리표 관리(추가·수정·삭제·기본값 복원) 검증.

- 필터 줄 끝의 '🏷️ 꼬리표 관리'로 진입
- 새 꼬리표(운동 / 필라테스,헬스) 추가 → 새 메모가 #운동으로 자동 분류
- 기존 꼬리표 이름·낱말 수정(기본 꼬리표 포함) → 필터 칩·메모 칩·자동 분류에 즉시 반영
- 삭제해도 메모와 그 꼬리표 데이터는 남는지
- 기본값 복원, 새로고침 유지, 모바일·데스크톱 레이아웃, 콘솔 오류 0

실행
  python3 projects/memo-inbox/verify_tags.py                 # 로컬
  MEMO_BASE=https://achiever2520.github.io/memo-inbox/ \
    python3 projects/memo-inbox/verify_tags.py               # 라이브
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8772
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


def filters(page):
    return page.evaluate("""() => {
      const out = [];
      document.querySelectorAll('#filters .chip').forEach(c => out.push({
        key: c.dataset.filter || '', cls: c.className, text: c.innerText.replace(/\\s+/g,' ').trim()
      }));
      return out;
    }""")


def rule_rows(page):
    return page.evaluate("""() => [...document.querySelectorAll('#tagsList .tagrow')].map(r => ({
      key: r.dataset.key, text: r.innerText.replace(/\\s+/g,' ').trim()
    }))""")


def memo_tags(page, needle):
    return page.evaluate("""(needle) => {
      const it = [...document.querySelectorAll('.item')].find(i => i.innerText.includes(needle));
      return it ? [...it.querySelectorAll('.tag')].map(t => t.innerText) : null;
    }""", needle)


def add_memo(page, text):
    page.fill("#input", text)
    page.wait_for_timeout(80)
    hint = page.inner_text("#hint")
    page.press("#input", "Enter")
    page.wait_for_timeout(260)
    # 같은 꼬리표 메모가 있으면 저장할 때 '이어서 합칠까요?' 확인 시트가 뜬다
    # (v9 추가 기능) — 이 테스트는 항상 새 메모로 저장한다.
    if page.evaluate("document.getElementById('mergeSheet').classList.contains('open')"):
        page.click("#mergeNewBtn")
        page.wait_for_timeout(300)
    return hint


def open_tags(page):
    page.click('#filters .chip.manage')
    page.wait_for_timeout(320)


def add_rule(page, name, kws):
    page.fill("#newTagName", name)
    page.fill("#newTagKw", kws)
    page.click("#newTagAdd")
    page.wait_for_timeout(300)


def run(pw):
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(url(), wait_until="load")
    page.wait_for_timeout(900)

    # ── 0. 진입점 ──
    fs = filters(page)
    check("필터 줄 끝에 꼬리표 관리 칩", any("manage" in f["cls"] for f in fs), [f["text"] for f in fs][-2:])
    check("기본 꼬리표 8개 + 관리 칩", len([f for f in fs if f["key"]]) == 8, len([f for f in fs if f["key"]]))

    open_tags(page)
    check("꼬리표 관리 시트 열림", page.locator("#tagsSheet.open").count() == 1)
    rows = rule_rows(page)
    check("기본 꼬리표 7개 목록", len(rows) == 7, [r["key"] for r in rows])
    check("꼬리표 행에 자동 분류 낱말 보임", "필라테스" not in rows[0]["text"] and len(rows[0]["text"]) > 3, rows[0]["text"])

    # ── 1. 새 꼬리표 추가 ──
    add_rule(page, "운동", "필라테스, 헬스")
    rows = rule_rows(page)
    check("새 꼬리표 #운동 추가", any(r["key"] == "운동" for r in rows), [r["key"] for r in rows])
    운동 = [r for r in rows if r["key"] == "운동"]
    check("추가한 낱말이 목록에 보임", bool(운동) and "필라테스" in 운동[0]["text"], 운동[0]["text"] if 운동 else "")
    fs = filters(page)
    check("필터에 #운동 칩 생김", any(f["key"] == "운동" for f in fs), [f["key"] for f in fs])
    page.screenshot(path=os.path.join(OUT, "memo_tags_mobile_sheet.png"))

    page.click("#tagsClose")
    page.wait_for_timeout(320)

    # ── 2. 자동 분류 ──
    hint = add_memo(page, "오늘 필라테스 예약")
    check("입력 미리보기에 #운동", "#운동" in hint, hint.replace("\n", " "))
    tags = memo_tags(page, "필라테스")
    check("메모에 #운동 자동 부착", bool(tags) and tags[0] == "운동", tags)

    page.click('#filters .chip[data-filter="운동"]')
    page.wait_for_timeout(220)
    check("필터 #운동 → 1개", page.locator(".item").count() == 1, page.locator(".item").count())
    page.click('#filters .chip[data-filter="전체"]')
    page.wait_for_timeout(150)

    # ── 3. 기존(사용자) 꼬리표 수정: 이름 + 낱말 ──
    open_tags(page)
    page.click('#tagsList .tagrow[data-key="운동"] [data-act="edit"]')
    page.wait_for_timeout(220)
    check("수정 폼 열림", page.locator('#tagsList .tagrow.editing').count() == 1)
    page.fill('#tagsList .tagrow.editing .t-name', "운동루틴")
    page.fill('#tagsList .tagrow.editing .t-kw', "필라테스, 헬스, 요가")
    page.click('#tagsList .tagrow.editing [data-act="save"]')
    page.wait_for_timeout(320)
    rows = rule_rows(page)
    check("이름 변경 → #운동루틴", any(r["key"] == "운동루틴" for r in rows) and not any(r["key"] == "운동" for r in rows),
          [r["key"] for r in rows])
    fs = filters(page)
    check("필터 칩도 #운동루틴", any(f["key"] == "운동루틴" for f in fs) and not any(f["key"] == "운동" for f in fs),
          [f["key"] for f in fs])
    page.click("#tagsClose")
    page.wait_for_timeout(300)
    tags = memo_tags(page, "필라테스")
    check("기존 메모 꼬리표도 새 이름으로", bool(tags) and tags[0] == "운동루틴", tags)

    hint = add_memo(page, "내일 요가 수업")
    check("새로 넣은 낱말로 자동 분류", "#운동루틴" in hint, hint.replace("\n", " "))

    # ── 3-2. 필터를 걸어 둔 채 이름을 바꿔도 보던 목록이 유지되는지 ──
    page.click('#filters .chip[data-filter="운동루틴"]')
    page.wait_for_timeout(220)
    open_tags(page)
    page.click('#tagsList .tagrow[data-key="운동루틴"] [data-act="edit"]')
    page.wait_for_timeout(220)
    page.fill('#tagsList .tagrow.editing .t-name', "운동일지")
    page.click('#tagsList .tagrow.editing [data-act="save"]')
    page.wait_for_timeout(320)
    page.click("#tagsClose")
    page.wait_for_timeout(320)
    check("필터를 걸어 둔 채 이름을 바꿔도 목록 유지", page.locator(".item").count() >= 1, page.locator(".item").count())
    on = page.evaluate("() => { const c = document.querySelector('#filters .chip.on'); return c ? c.innerText.trim() : ''; }")
    check("바뀐 이름으로 필터가 따라감", "운동일지" in on, on)
    page.click('#filters .chip[data-filter="전체"]')
    page.wait_for_timeout(180)

    # ── 4. 기본 꼬리표도 수정 가능 ──
    open_tags(page)
    page.click('#tagsList .tagrow[data-key="콘텐츠소재"] [data-act="edit"]')
    page.wait_for_timeout(200)
    page.fill('#tagsList .tagrow.editing .t-kw', "릴스, 테니스")
    page.click('#tagsList .tagrow.editing [data-act="save"]')
    page.wait_for_timeout(300)
    page.click("#tagsClose")
    page.wait_for_timeout(300)
    hint = add_memo(page, "테니스 레슨")
    check("기본 꼬리표 낱말 수정 반영 (#콘텐츠소재)", "#콘텐츠소재" in hint, hint.replace("\n", " "))

    # ── 5. 삭제: 목록에서 사라지고, 메모의 꼬리표는 남는다 ──
    open_tags(page)
    page.click('#tagsList .tagrow[data-key="운동일지"] [data-act="del"]')
    page.wait_for_timeout(220)
    check("삭제 확인 단계(정말 삭제)", "정말 삭제" in page.inner_text('#tagsList .tagrow[data-key="운동일지"]'))
    before_items = page.locator(".item").count()
    page.click('#tagsList .tagrow[data-key="운동일지"] [data-act="del"]')
    page.wait_for_timeout(350)
    rows = rule_rows(page)
    check("꼬리표 삭제됨", not any(r["key"] == "운동일지" for r in rows), [r["key"] for r in rows])
    check("삭제해도 메모는 그대로", page.locator(".item").count() == before_items, page.locator(".item").count())
    toast = page.inner_text("#toast")
    check("삭제 안내 토스트", "지웠어요" in toast, toast)
    page.click("#tagsClose")
    page.wait_for_timeout(320)
    tags = memo_tags(page, "필라테스")
    check("메모에 붙은 꼬리표 데이터는 보존", bool(tags) and tags[0] == "운동일지", tags)
    fs = filters(page)
    check("지운 꼬리표는 필터에 dashed 커스텀 칩으로", any(f["key"] == "운동일지" and "custom" in f["cls"] for f in fs),
          [f for f in fs if f["key"] == "운동일지"])

    # ── 6. 할일 이름을 바꿔도 완료 체크가 따라가는지 ──
    open_tags(page)
    page.click('#tagsList .tagrow[data-key="할일"] [data-act="edit"]')
    page.wait_for_timeout(200)
    page.fill('#tagsList .tagrow.editing .t-name', "투두")
    page.click('#tagsList .tagrow.editing [data-act="save"]')
    page.wait_for_timeout(320)
    page.click("#tagsClose")
    page.wait_for_timeout(300)
    hint = add_memo(page, "환불 문의 전화하기")
    check("이름 바꾼 할일로 자동 분류", "#투두" in hint, hint.replace("\n", " "))
    has_check = page.evaluate("""() => {
      const it = [...document.querySelectorAll('.item')].find(i => i.innerText.includes('환불 문의'));
      return it ? !!it.querySelector('.check') : null;
    }""")
    check("이름을 바꿔도 완료 체크 동그라미 유지", has_check is True, has_check)
    page.click(".item .check")
    page.wait_for_timeout(200)
    check("완료 체크 동작", page.locator(".item.done").count() >= 1, page.locator(".item.done").count())

    # ── 7. 기본값 복원 ──
    open_tags(page)
    page.click("#resetTags")
    page.wait_for_timeout(350)
    rows = rule_rows(page)
    keys = [r["key"] for r in rows]
    check("기본값 복원 → 기본 7개", keys == ["할일", "콘텐츠소재", "깨달음", "아이디어", "사업·B2B", "쇼핑·생활", "감정·일기"], keys)
    page.click("#tagsClose")
    page.wait_for_timeout(300)
    hint = add_memo(page, "테니스 레슨")
    check("복원 후 수정한 낱말은 사라짐", "#" not in hint or "콘텐츠소재" not in hint, hint.replace("\n", " "))

    # ── 8. 새로고침 후에도 꼬리표 설정 유지 ──
    open_tags(page)
    add_rule(page, "레퍼런스", "벤치마킹")
    page.click("#tagsClose")
    page.wait_for_timeout(250)
    page.reload(wait_until="load")
    page.wait_for_timeout(900)
    fs = filters(page)
    check("새로고침 후 커스텀 꼬리표 유지", any(f["key"] == "레퍼런스" for f in fs), [f["key"] for f in fs])
    hint = add_memo(page, "벤치마킹 계정 저장")
    check("새로고침 후에도 자동 분류 동작", "#레퍼런스" in hint, hint.replace("\n", " "))

    # ── 9. 레이아웃 ──
    check("모바일: 가로 넘침 없음",
          page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    open_tags(page)
    box = page.evaluate("""() => {
      const s = document.getElementById('tagsSheet').getBoundingClientRect();
      return {l: s.left, r: s.right, w: window.innerWidth};
    }""")
    check("모바일: 관리 시트가 화면 안에", box["l"] >= -1 and box["r"] <= box["w"] + 1, box)
    page.screenshot(path=os.path.join(SHOTS, "memo_tags_mobile.png"))
    page.click("#tagsClose")
    page.wait_for_timeout(250)
    state = ctx.storage_state()

    # ── 10. 데스크톱 ──
    dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                               locale="ko-KR", timezone_id="Asia/Seoul", storage_state=state)
    dp = dctx.new_page()
    derrs = []
    dp.on("console", lambda m: derrs.append("console: " + m.text) if m.type == "error" else None)
    dp.on("pageerror", lambda e: derrs.append("pageerror: " + str(e)))
    dp.goto(url(), wait_until="load")
    dp.wait_for_timeout(800)
    check("데스크톱: 2단", len(dp.evaluate("getComputedStyle(document.querySelector('.layout')).gridTemplateColumns").split()) == 2)
    check("데스크톱: 가로 넘침 없음",
          dp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    open_tags(dp)
    check("데스크톱: 관리 시트 열림", dp.locator("#tagsSheet.open").count() == 1)
    dp.screenshot(path=os.path.join(OUT, "memo_tags_desktop_sheet.png"))
    dp.click("#tagsClose")
    dp.wait_for_timeout(300)
    dp.screenshot(path=os.path.join(OUT, "memo_tags_desktop.png"))

    # 도움말 시트의 진입점
    dp.click("#helpBtn")
    dp.wait_for_timeout(320)
    dp.click("#helpManageTags")
    dp.wait_for_timeout(320)
    check("도움말 → 꼬리표 관리 진입", dp.locator("#tagsSheet.open").count() == 1)
    dp.click("#tagsClose")
    dp.wait_for_timeout(200)

    check("모바일 콘솔 오류 없음", len(errs) == 0, errs[:3])
    check("데스크톱 콘솔 오류 없음", len(derrs) == 0, derrs[:3])
    browser.close()


def main():
    httpd = None if BASE else serve()
    try:
        with sync_playwright() as pw:
            run(pw)
    finally:
        if httpd:
            httpd.shutdown()
    bad = [r for r in results if not r[1]]
    print("\n===== %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for n, o, d in bad:
        print("FAILED:", n, d)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
