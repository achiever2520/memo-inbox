"""피클 미니앱(memo-inbox) 검증 스크립트.

- 외부 요청(CDN·폰트·이미지)이 전혀 없는지
- 390x844 · 1280x800 레이아웃
- 입력 → 자동 꼬리표 → 필터 → 검색 → 완료 → 고정 → 수정 → 삭제
- localStorage에 항목마다 다른 키로 저장되고 새로고침 후 유지되는지
실행:  python3 projects/memo-inbox/verify_miniapp.py
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mini-apps", "memo-inbox"))
SHOTS = "/workspace/browser"
os.makedirs(SHOTS, exist_ok=True)
PORT = 8767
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


def run(pw):
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs, external = [], []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(("http://127.0.0.1", "data:")) else None)

    page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    page.wait_for_timeout(300)

    check("미니앱: 제목", page.title() == "성취자 인박스", page.title())
    check("미니앱: <html data-wide>", page.evaluate("document.documentElement.hasAttribute('data-wide')"))
    check("미니앱: 외부 요청 없음", len(external) == 0, external[:4])
    check("미니앱: 가로 넘침 없음",
          page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    check("미니앱: 로그인 UI 없음", page.locator("#authBtn").count() == 0)
    check("미니앱: 피클에게 정리 링크", page.locator('a[href^="prompt:"]').count() >= 1)

    memos = [
        "릴스 후킹 첫 문장 다시 써보기",
        "미스터카츠 이중결제 환불 문의 전화해야 해",
        "잘되는 계정은 결국 본질을 반복한다는 걸 느꼈다",
        "훅팟 B2B 가격 구조 다시 잡기",
        "앱에 자동 분류 기능 만들기",
        "내일 카페에서 옷 사야지",
    ]
    for m in memos:
        page.fill("#input", m)
        page.press("#input", "Enter")
        page.wait_for_timeout(150)
    check("미니앱: 6개 저장", page.locator(".item").count() == 6, page.locator(".item").count())

    keys = page.evaluate("Object.keys(localStorage)")
    item_keys = [k for k in keys if k.startswith("memo_inbox_item_")]
    check("저장: 항목마다 따로 키", len(item_keys) == 6, keys)
    check("저장: 순서 키", "memo_inbox_order" in keys, keys)

    # 필터·검색·완료
    page.click('.chip[data-filter="할일"]')
    page.wait_for_timeout(150)
    check("필터 #할일", page.locator(".item").count() == 1, page.locator(".item").count())
    page.click('.chip[data-filter="전체"]')

    page.click("#searchBtn")
    page.fill("#searchInput", "훅팟")
    page.wait_for_timeout(200)
    check("검색", page.locator(".item").count() == 1, page.locator(".item").count())
    page.click("#searchClose")
    page.wait_for_timeout(150)

    page.click('.chip[data-filter="할일"]')
    page.wait_for_timeout(150)
    page.click(".item .check")
    page.wait_for_timeout(200)
    check("완료 체크", page.locator(".item.done").count() == 1)
    page.click('.chip[data-filter="전체"]')

    # 고정 + 꼬리표 편집
    page.locator(".item").first.locator(".txt").click()
    page.wait_for_timeout(350)
    page.click("#pinBtn")
    page.wait_for_timeout(120)
    page.click("#editSave")
    page.wait_for_timeout(250)
    check("고정 그룹", page.locator(".group.pin .item").count() == 1)

    # 꼬리표 관리 — 미니앱도 이 기기에 설정을 저장한다
    page.click("#filters .chip.manage")
    page.wait_for_timeout(320)
    check("꼬리표 관리 열림", page.locator("#tagsSheet.open").count() == 1)
    page.fill("#newTagName", "운동")
    page.fill("#newTagKw", "필라테스")
    page.click("#newTagAdd")
    page.wait_for_timeout(320)
    check("꼬리표 추가", page.locator('#tagsList .tagrow[data-key="운동"]').count() == 1)
    page.click("#tagsClose")
    page.wait_for_timeout(280)
    page.fill("#input", "오늘 필라테스")
    page.wait_for_timeout(100)
    hint = page.inner_text("#hint")
    page.press("#input", "Enter")
    page.wait_for_timeout(280)
    check("새 꼬리표로 자동 분류", "#운동" in hint, hint.replace("\n", " "))
    check("꼬리표 설정 저장", page.evaluate("!!localStorage.getItem('memo_inbox_rules')"))

    # 삭제는 키도 지우는지
    before = page.locator(".item").count()
    page.locator(".item").last.locator(".txt").click()
    page.wait_for_timeout(300)
    page.click("#delBtn")
    page.wait_for_timeout(100)
    page.click("#delBtn")
    page.wait_for_timeout(300)
    check("삭제", page.locator(".item").count() == before - 1)
    keys2 = page.evaluate("Object.keys(localStorage)")
    n_items = len([k for k in keys2 if k.startswith("memo_inbox_item_")])
    check("삭제 시 저장 키도 제거", n_items == before - 1, f"keys={n_items}")

    page.reload(wait_until="networkidle")
    page.wait_for_timeout(500)
    check("새로고침 후 유지", page.locator(".item").count() == before - 1, page.locator(".item").count())
    check("새로고침 후 꼬리표 유지", page.locator('#filters .chip[data-filter="운동"]').count() == 1)
    page.screenshot(path=os.path.join(SHOTS, "memo_mini_mobile.png"))
    page.screenshot(path=os.path.join(SHOTS, "memo_mini_mobile_full.png"), full_page=True)

    dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                               locale="ko-KR", storage_state=ctx.storage_state())
    dp = dctx.new_page()
    dp.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    dp.wait_for_timeout(400)
    check("미니앱 데스크톱: 2단",
          len(dp.evaluate("getComputedStyle(document.querySelector('.layout')).gridTemplateColumns").split()) == 2)
    check("미니앱 데스크톱: 넘침 없음",
          dp.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
    check("미니앱 데스크톱: 메모 보임", dp.locator(".item").count() == before - 1)
    dp.screenshot(path=os.path.join(SHOTS, "memo_mini_desktop.png"))

    check("미니앱: JS 오류 없음", len(errs) == 0, errs[:3])
    browser.close()


if __name__ == "__main__":
    httpd = serve()
    try:
        with sync_playwright() as pw:
            run(pw)
    finally:
        httpd.shutdown()
    bad = [r for r in results if not r[1]]
    print("\n===== %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for b in bad:
        print("FAILED:", b[0], b[2])
    sys.exit(1 if bad else 0)
