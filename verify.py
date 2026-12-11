"""메모 인박스 웹 버전 검증 스크립트.
로컬 정적 서버를 띄우고(이 스크립트가 직접) 모바일 390x844 · 데스크톱 1280x800에서
입력 → 자동 꼬리표 → 필터 → 검색 → 완료 체크 → 고정 → 수정 → 삭제를 확인하고 스크린샷을 남긴다.
실행:  python3 verify.py       (프로젝트 루트에서)
"""
import http.server
import socketserver
import threading
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join("/workspace", "downloads")
SHOTS = os.path.join("/workspace", "browser")
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

PORT = 8766
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd


MEMOS = [
    ("릴스 후킹 첫 문장 다시 써보기", ["콘텐츠소재"]),
    ("미스터카츠 이중결제 환불 문의 전화해야 해", ["할일"]),
    ("잘되는 계정은 결국 본질을 반복한다는 걸 느꼈다", ["깨달음"]),
    ("훅팟 B2B 가격 구조 다시 잡기", ["사업·B2B"]),
    ("내일 카페에서 옷 사야지 #쇼핑", ["쇼핑·생활"]),
    ("앱에 자동 분류 기능 만들기", ["아이디어"]),
    ("요즘 기분이 좋아", ["감정·일기"]),
]


def run(pw, httpd, storage=None):
    browser = pw.chromium.launch()

    # ── 모바일: 빈 화면 → 입력 → 자동 분류 ──
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    page.wait_for_timeout(400)

    check("모바일: 제목 표시", page.title().startswith("성취자 인박스"), page.title())
    check("모바일: 가로 스크롤 없음",
          page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    page.screenshot(path=os.path.join(SHOTS, "memo_mobile_empty.png"))

    # 자동 분류 결과 먼저 확인
    for text, expected in MEMOS:
        page.fill("#input", text)
        page.wait_for_timeout(60)
        hint = page.inner_text("#hint")
        for e in expected:
            check(f"자동분류 미리보기 [{text[:16]}…] → #{e}", "#" + e in hint, hint)
        page.press("#input", "Enter")
        page.wait_for_timeout(220)

    n = page.locator(".item").count()
    check("모바일: 7개 저장", n == 7, f"items={n}")
    check("모바일: 저장 후 입력창 비움", page.input_value("#input") == "")

    counts = page.evaluate("""() => {
      const out = {};
      document.querySelectorAll('.chip').forEach(c => out[c.dataset.filter] = c.innerText.trim());
      return out;
    }""")
    check("필터 카운트: 전체 7", counts.get("전체", "").endswith("7"), counts.get("전체"))
    check("필터 카운트: 콘텐츠소재 1", counts.get("콘텐츠소재", "").endswith("1"), counts.get("콘텐츠소재"))
    check("커스텀 태그 탭 없음(#쇼핑은 정규화)", "쇼핑" not in counts, list(counts))

    # 꼬리표 칩이 실제로 붙었는지 (릴스 메모 찾기)
    first_tags = page.evaluate("""() => {
      const items = [...document.querySelectorAll('.item')];
      const it = items.find(i => i.innerText.includes('릴스'));
      return it ? [...it.querySelectorAll('.tag')].map(t => t.innerText) : [];
    }""")
    check("릴스 메모에 #콘텐츠소재 칩", any("콘텐츠소재" in t for t in first_tags), first_tags)
    all_tags = page.evaluate("""() => [...document.querySelectorAll('.item')].map(i => ({
      t: i.innerText.split(String.fromCharCode(10)).join(' ').slice(0,18),
      tags: [...i.querySelectorAll('.tag')].map(x => x.innerText)
    }))""")
    print("  태그 결과:", all_tags)

    # ── 필터 ──
    page.click('.chip[data-filter="할일"]')
    page.wait_for_timeout(200)
    cnt = page.locator(".item").count()
    check("필터 #할일 → 1개", cnt == 1, f"items={cnt}")
    page.click('.chip[data-filter="전체"]')
    page.wait_for_timeout(150)

    # ── 검색 ──
    page.click("#searchBtn")
    page.fill("#searchInput", "훅팟")
    page.wait_for_timeout(250)
    cnt = page.locator(".item").count()
    check("검색 '훅팟' → 1개", cnt == 1, f"items={cnt}")
    page.screenshot(path=os.path.join(SHOTS, "memo_mobile_search.png"))
    page.click("#searchClose")
    page.wait_for_timeout(200)

    # ── 완료 체크 (할일) ──
    page.click('.chip[data-filter="할일"]')
    page.wait_for_timeout(200)
    page.click(".item .check")
    page.wait_for_timeout(250)
    done = page.locator(".item.done").count()
    check("할일 완료 체크", done == 1, f"done={done}")
    page.click('.chip[data-filter="전체"]')
    page.wait_for_timeout(150)

    # ── 고정 ──
    page.locator(".item").nth(2).locator(".txt").click()
    page.wait_for_timeout(350)
    page.screenshot(path=os.path.join(SHOTS, "memo_mobile_sheet.png"))
    page.click("#pinBtn")
    page.wait_for_timeout(200)
    page.click("#editSave")
    page.wait_for_timeout(300)
    pinned = page.locator(".group.pin").count()
    check("핀 고정 그룹 생김", pinned == 1, f"groups={pinned}")

    # ── 꼬리표 수동 편집 ──
    page.locator(".group.pin .item").first.locator(".txt").click()
    page.wait_for_timeout(300)
    page.click('#editTags [data-tag="할일"]')
    page.wait_for_timeout(100)
    active = page.locator('#editTags .tagbtn.on').count()
    check("꼬리표 수동 추가", active >= 2, f"on={active}")
    page.click("#editSave")
    page.wait_for_timeout(250)

    # ── 삭제 ──
    before = page.locator(".item").count()
    page.locator(".item").last.locator(".txt").click()
    page.wait_for_timeout(300)
    page.click("#delBtn")
    page.wait_for_timeout(120)
    page.click("#delBtn")
    page.wait_for_timeout(350)
    after = page.locator(".item").count()
    check("삭제 (두 번 눌러 확인)", after == before - 1, f"{before}→{after}")

    # ── 새로고침 후 유지 ──
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(500)
    check("새로고침 후에도 저장 유지", page.locator(".item").count() == after,
          page.locator(".item").count())

    page.screenshot(path=os.path.join(SHOTS, "memo_mobile_list.png"))
    page.screenshot(path=os.path.join(SHOTS, "memo_mobile_full.png"), full_page=True)

    check("모바일: JS 오류 없음", len(errs) == 0, errs[:3])
    has_sb = page.evaluate("typeof window.supabase !== 'undefined'")
    check("Supabase SDK 로드(로그인 가능)", has_sb, str(has_sb))

    state = ctx.storage_state()

    # ── 데스크톱: 같은 데이터로 넓은 화면 ──
    dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                               locale="ko-KR", timezone_id="Asia/Seoul", storage_state=state)
    dpage = dctx.new_page()
    derrs = []
    dpage.on("console", lambda m: derrs.append(m.type + ": " + m.text) if m.type == "error" else None)
    dpage.on("pageerror", lambda e: derrs.append("pageerror: " + str(e)))
    dpage.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    dpage.wait_for_timeout(600)

    check("데스크톱: 가로 넘침 없음",
          dpage.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          dpage.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    two_col = dpage.evaluate("getComputedStyle(document.querySelector('.layout')).gridTemplateColumns")
    check("데스크톱: 2단 레이아웃", len(two_col.split()) == 2, two_col)
    check("데스크톱: 저장된 메모 보임", dpage.locator(".item").count() == after)
    dpage.screenshot(path=os.path.join(SHOTS, "memo_desktop.png"))
    dpage.screenshot(path=os.path.join(SHOTS, "memo_desktop_full.png"), full_page=True)
    check("데스크톱: JS 오류 없음", len(derrs) == 0, derrs[:3])

    browser.close()


if __name__ == "__main__":
    httpd = serve()
    try:
        with sync_playwright() as pw:
            run(pw, httpd)
    finally:
        httpd.shutdown()
    bad = [r for r in results if not r[1]]
    print("\n===== %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for name, ok, detail in bad:
        print("FAILED:", name, detail)
    sys.exit(1 if bad else 0)
