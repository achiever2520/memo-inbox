"""로그인 모달의 카카오 버튼 로컬 점검 — 배치·색·클릭 시 카카오로 이동하는지.
실행:  python3 projects/memo-inbox/check_kakao.py
"""
import os
from playwright.sync_api import sync_playwright

LOCAL = "file:///workspace/projects/memo-inbox/index.html"
SHOTS = "/workspace/browser/kakao"
os.makedirs(SHOTS, exist_ok=True)
ok_all = True
total, passed = 0, 0


def check(name, ok, detail=""):
    global ok_all, total, passed
    total += 1
    passed += 1 if ok else 0
    ok_all = ok_all and bool(ok)
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


with sync_playwright() as pw:
    for label, vp in [("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1280, "height": 800})]:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport=vp, device_scale_factor=2, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(LOCAL, wait_until="load")
        page.wait_for_timeout(1200)
        page.click("#authBtn")
        page.wait_for_timeout(500)

        btn = page.locator("#kakaoBtn")
        check(f"{label}: 카카오 버튼 보임", btn.is_visible())
        check(f"{label}: 버튼 문구", "카카오로 1초 시작" in btn.inner_text(), btn.inner_text().strip())
        bg = btn.evaluate("e => getComputedStyle(e).backgroundColor")
        check(f"{label}: 배경 #FEE500", bg == "rgb(254, 229, 0)", bg)
        div = page.locator(".or-line")
        check(f"{label}: '또는 이메일로' 구분선", div.is_visible() and "또는 이메일로" in div.inner_text())
        # 배치: 카카오 버튼이 탭·이메일 입력보다 위
        y_btn = btn.bounding_box()["y"]
        y_tab = page.locator(".authtabs").bounding_box()["y"]
        y_mail = page.locator("#authEmail").bounding_box()["y"]
        check(f"{label}: 최상단 배치 (버튼<탭<이메일)", y_btn < y_tab < y_mail,
              f"{y_btn:.0f} < {y_tab:.0f} < {y_mail:.0f}")
        check(f"{label}: 모달 세로 넘침 없음",
              page.evaluate("() => { const c=document.querySelector('#authModal .modal-card');"
                            " return c.getBoundingClientRect().bottom <= window.innerHeight + 1 }"),
              page.evaluate("() => { const c=document.querySelector('#authModal .modal-card');"
                            " return Math.round(c.getBoundingClientRect().top)+'+'+Math.round(c.getBoundingClientRect().height)"
                            "+'/'+window.innerHeight }"))
        page.screenshot(path=os.path.join(SHOTS, f"{label}_auth.png"))
        if label == "mobile":
            page.screenshot(path=os.path.join(SHOTS, "mobile_modal.png"),
                            clip={"x": 0, "y": vp["height"] - 620, "width": 390, "height": 620})
        page.locator("#kakaoBtn").screenshot(path=os.path.join(SHOTS, f"{label}_kakao_btn.png"))

        # 클릭 → 카카오 로그인 화면으로 넘어가는지 (실제 이동은 막고 URL만 확인)
        try:
            with page.expect_navigation(timeout=8000) as nav:
                btn.click()
            url = nav.value.url
        except Exception:
            url = page.url
        check(f"{label}: 클릭 시 카카오 OAuth로 이동",
              ("kauth.kakao.com" in url) or ("/auth/v1/authorize" in url), url[:120])
        print("  콘솔 에러:", errs[:3])
        ctx.close()
        browser.close()

print("\n===== %d/%d PASS =====" % (passed, total))
