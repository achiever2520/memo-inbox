"""v15 라이브 검증 — https://achiever2520.github.io/memo-inbox/

- 배포된 index.html에 `auth.updateUser(` 호출이 0곳인지(계정 메타데이터 저장 제거)
- sw.js 캐시가 `memo-inbox-v15`인지
- 로그인 없이(로컬 모드) 메모 작성 → 새로고침 유지
- 콘솔 에러 0 (로그인하지 않았으므로 Supabase 호출은 없다)

실행: python3 projects/memo-inbox/verify_live_v15.py
"""
import os
import re
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.environ.get("MEMO_BASE", "https://achiever2520.github.io/memo-inbox/")
BUST = "?v=1217_v15_%d" % (os.getpid() % 10000)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def fetch(url):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def main():
    html = fetch(BASE + BUST)
    sw = fetch(BASE.replace("index.html", "") + "sw.js" + BUST)

    check("sw.js 캐시 memo-inbox-v15", "memo-inbox-v15" in sw, sw.split("\n")[1] if sw else "")
    calls = [ln for ln in html.split("\n") if "auth.updateUser(" in ln and not ln.strip().startswith("//")]
    check("라이브 코드에 auth.updateUser 호출 0곳", len(calls) == 0, calls[:2])
    code_only = "\n".join(ln for ln in html.split("\n") if not ln.strip().startswith("//"))
    check("라이브 코드에 'memo_inbox_items' 쓰기 없음(주석 제외)",
          not re.search(r"updateUser\s*\(\s*\{\s*data\s*:\s*\{\s*memo_inbox_items", code_only))
    check("라이브 코드가 memo_inbox 테이블 upsert 사용", 'from("memo_inbox").upsert' in html)

    errs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--renderer-process-limit=2"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  locale="ko-KR", timezone_id="Asia/Seoul")
        page = ctx.new_page()
        page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE + BUST, wait_until="load")
        page.wait_for_timeout(1500)
        check("앱이 뜸(제목)", "성취자 인박스" in page.title(), page.title())

        text = "v15 라이브 검증 메모 " + str(os.getpid())
        page.fill("#input", text)
        page.press("#input", "Enter")
        page.wait_for_timeout(800)
        check("메모 작성됨", text in page.inner_text("#feed"))
        n1 = page.evaluate("() => (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || []).length")
        page.reload(wait_until="load")
        page.wait_for_timeout(1200)
        n2 = page.evaluate("() => (JSON.parse(localStorage.getItem('memo_inbox_v1')).items || []).length")
        check("새로고침 뒤에도 메모 유지", n1 == n2 and n1 >= 1, (n1, n2))
        check("새로고침 뒤에도 화면에 보임", text in page.inner_text("#feed"))

        # 정리 — 이 기기(브라우저 컨텍스트)의 localStorage에만 남으므로 컨텍스트를 닫으면 사라진다
        page.screenshot(path="/workspace/downloads/memo_inbox_v15_live_mobile.png")
        ctx.close()
        browser.close()

    check("콘솔 에러 0", len(errs) == 0, errs[:3])

    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
