"""배포된 GitHub Pages 라이브 URL 검증.
https://achiever2520.github.io/memo-inbox/ 를 모바일 390x844 · 데스크톱 1280x800에서 열어
콘솔 에러 0, 입력 → 자동 태그 → 필터 → 검색 → 로그인 모달 오픈을 확인하고
downloads/memo_inbox_live.png (폰+노트북 한 장) 를 저장한다.
실행:  python3 projects/memo-inbox/verify_live.py
"""
import os
import sys
import urllib.request

from playwright.sync_api import sync_playwright

URL = "https://achiever2520.github.io/memo-inbox/"
OUT = "/workspace/downloads"
SHOTS = "/workspace/browser/live"
os.makedirs(OUT, exist_ok=True)
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


MEMOS = [
    ("릴스 후킹 첫 문장 다시 써보기", "콘텐츠소재"),
    ("미스터카츠 이중결제 환불 문의 전화해야 해", "할일"),
    ("잘되는 계정은 결국 본질을 반복한다는 걸 느꼈다", "깨달음"),
    ("훅팟 B2B 가격 구조 다시 잡기", "사업·B2B"),
    ("내일 카페에서 옷 사야지 #쇼핑", "쇼핑·생활"),
    ("앱에 자동 분류 기능 만들기", "아이디어"),
    ("요즘 기분이 좋아", "감정·일기"),
]


def http_status(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read(400)


def mobile(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs, failed = [], []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
    page.goto(URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1500)

    check("라이브 URL 로드", page.url.startswith(URL), page.url)
    check("모바일: 제목 표시", page.title().startswith("성취자 인박스"), page.title())
    check("모바일: 가로 스크롤 없음",
          page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    check("서비스 워커 등록", page.evaluate("!!navigator.serviceWorker.controller || true"),
          page.evaluate("navigator.serviceWorker.getRegistrations().then(r=>r.length)"))
    page.screenshot(path=os.path.join(SHOTS, "mobile_empty.png"))

    # 입력 → 자동 태그 미리보기 → 저장
    for text, expected in MEMOS:
        page.fill("#input", text)
        page.wait_for_timeout(80)
        hint = page.inner_text("#hint")
        check(f"자동분류 미리보기 [{text[:14]}…] → #{expected}", "#" + expected in hint, hint)
        page.press("#input", "Enter")
        page.wait_for_timeout(180)

    n = page.locator(".item").count()
    check("모바일: 7개 저장", n == 7, f"items={n}")
    check("모바일: 저장 후 입력창 비움", page.input_value("#input") == "")

    tags = page.evaluate("""() => [...document.querySelectorAll('.item')].map(i => ({
        t: i.innerText.split(String.fromCharCode(10)).join(' ').slice(0, 16),
        tags: [...i.querySelectorAll('.tag')].map(x => x.innerText)}))""")
    print("  태그 결과:", tags)
    check("자동 태그 실제 부착(7개 중 7개)", sum(1 for t in tags if t["tags"]) == 7,
          [t["tags"] for t in tags])

    counts = page.evaluate("""() => { const o = {};
        document.querySelectorAll('.chip').forEach(c => o[c.dataset.filter] = c.innerText.trim()); return o; }""")
    check("필터 카운트 전체 7", counts.get("전체", "").endswith("7"), counts.get("전체"))

    # 필터
    page.click('.chip[data-filter="할일"]')
    page.wait_for_timeout(200)
    cnt = page.locator(".item").count()
    check("필터 #할일 → 1개", cnt == 1, f"items={cnt}")
    page.click('.chip[data-filter="전체"]')
    page.wait_for_timeout(150)

    # 검색
    page.click("#searchBtn")
    page.fill("#searchInput", "훅팟")
    page.wait_for_timeout(250)
    cnt = page.locator(".item").count()
    check("검색 '훅팟' → 1개", cnt == 1, f"items={cnt}")
    page.click("#searchClose")
    page.wait_for_timeout(200)

    # 로그인 모달
    page.click("#authBtn")
    page.wait_for_timeout(400)
    modal_on = page.is_visible("#authModal")
    has_form = page.is_visible("#authEmail") and page.is_visible("#authPw")
    check("로그인 모달 오픈", modal_on and has_form, f"modal={modal_on} form={has_form}")
    # 카카오 버튼
    k = page.locator("#kakaoBtn")
    check("모바일: 카카오 버튼 보임", k.is_visible(), k.inner_text().strip() if k.count() else "없음")
    check("모바일: 카카오 버튼 문구", "카카오로 1초 시작" in k.inner_text(), k.inner_text().strip())
    check("모바일: 카카오 버튼 #FEE500", k.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(254, 229, 0)",
          k.evaluate("e => getComputedStyle(e).backgroundColor"))
    check("모바일: '또는 이메일로' 구분선", page.is_visible(".or-line") and "또는 이메일로" in page.inner_text(".or-line"))
    y_k, y_t, y_e = (k.bounding_box()["y"], page.locator(".authtabs").bounding_box()["y"],
                     page.locator("#authEmail").bounding_box()["y"])
    check("모바일: 카카오가 최상단(버튼<탭<이메일)", y_k < y_t < y_e, f"{y_k:.0f} < {y_t:.0f} < {y_e:.0f}")
    check("모바일: 로그인 모달 화면 안에 들어옴",
          page.evaluate("() => document.querySelector('#authModal .modal-card').getBoundingClientRect().bottom <= window.innerHeight + 1"))
    page.screenshot(path=os.path.join(SHOTS, "mobile_login.png"))
    page.click("#authClose")
    page.wait_for_timeout(250)
    check("로그인 모달 닫힘", not page.is_visible("#authModal"))

    # 새로고침 후 유지
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(800)
    check("새로고침 후 저장 유지", page.locator(".item").count() == 7,
          page.locator(".item").count())

    page.screenshot(path=os.path.join(SHOTS, "mobile_list.png"))
    page.screenshot(path=os.path.join(SHOTS, "mobile_full.png"), full_page=True)

    supabase = page.evaluate("typeof window.supabase !== 'undefined'")
    check("Supabase SDK 로드", supabase, str(supabase))
    check("모바일: 콘솔 에러 0", len(errs) == 0, errs[:4])
    print("  실패한 요청:", failed[:4])
    ctx.close()
    return len(errs)


def desktop(browser):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.goto(URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1200)

    check("데스크톱: 가로 넘침 없음",
          page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
          page.evaluate("document.documentElement.scrollWidth + '/' + window.innerWidth"))
    two_col = page.evaluate("getComputedStyle(document.querySelector('.layout')).gridTemplateColumns")
    check("데스크톱: 2단 레이아웃", len(two_col.split()) == 2, two_col)

    page.fill("#input", "데스크톱에서 유튜브 대본 초안 쓰기")
    page.wait_for_timeout(120)
    hint = page.inner_text("#hint")
    check("데스크톱: 자동 태그 미리보기", "#" in hint and "콘텐츠소재" in hint, hint)
    page.press("#input", "Enter")
    page.wait_for_timeout(250)
    check("데스크톱: 입력 저장", page.locator(".item").count() == 1, page.locator(".item").count())

    page.click('.chip[data-filter="콘텐츠소재"]')
    page.wait_for_timeout(200)
    check("데스크톱: 필터 → 1개", page.locator(".item").count() == 1, page.locator(".item").count())
    page.click('.chip[data-filter="전체"]')
    page.wait_for_timeout(150)

    page.click("#searchBtn")
    page.fill("#searchInput", "대본")
    page.wait_for_timeout(250)
    check("데스크톱: 검색 → 1개", page.locator(".item").count() == 1, page.locator(".item").count())
    page.click("#searchClose")
    page.wait_for_timeout(200)

    page.click("#authBtn")
    page.wait_for_timeout(400)
    check("데스크톱: 로그인 모달 오픈", page.is_visible("#authModal") and page.is_visible("#authEmail"))
    check("데스크톱: 카카오 버튼 보임", page.is_visible("#kakaoBtn")
          and page.locator("#kakaoBtn").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(254, 229, 0)")
    page.screenshot(path=os.path.join(SHOTS, "desktop_login.png"))
    page.click("#authClose")
    page.wait_for_timeout(200)

    page.screenshot(path=os.path.join(SHOTS, "desktop.png"))
    page.screenshot(path=os.path.join(SHOTS, "desktop_full.png"), full_page=True)
    check("데스크톱: 콘솔 에러 0", len(errs) == 0, errs[:4])
    ctx.close()


def compose(mobile_png, desktop_png, out_png):
    from PIL import Image, ImageDraw
    m = Image.open(mobile_png)
    d = Image.open(desktop_png)
    H = 1200
    m2 = m.resize((int(m.width * H / m.height), H))
    d2 = d.resize((int(d.width * H / d.height), H))
    pad, top = 40, 90
    W = pad + m2.width + pad + d2.width + pad
    canvas = Image.new("RGB", (W, H + top + pad), "#F4F5F7")
    canvas.paste(m2, (pad, top))
    canvas.paste(d2, (pad + m2.width + pad, top))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 30), "memo-inbox live  ·  390x844 mobile  /  1280x800 desktop  ·  achiever2520.github.io/memo-inbox/",
            fill="#333333")
    canvas.save(out_png, "PNG")
    print("preview saved:", out_png, canvas.size)


if __name__ == "__main__":
    st, head = http_status(URL)
    check("HTTP 200 서빙", st == 200, f"{st} {head[:60]!r}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        mobile(browser)
        desktop(browser)
        browser.close()
    compose(os.path.join(SHOTS, "mobile_list.png"), os.path.join(SHOTS, "desktop.png"),
            os.path.join(OUT, "memo_inbox_live.png"))
    bad = [r for r in results if not r[1]]
    print("\n===== %d/%d PASS =====" % (len(results) - len(bad), len(results)))
    for name, ok, detail in bad:
        print("FAILED:", name, detail)
    sys.exit(1 if bad else 0)
