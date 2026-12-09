"""미니앱 버전(mini-apps/memo-inbox/index.html) 검증 — 저장소·로그인 계층이 빠진 판본에서도 시점이 동작하는지."""
import http.server, json, os, socketserver, threading, time
from playwright.sync_api import sync_playwright

DIR = "/workspace/mini-apps/memo-inbox"
PORT = 8799
h = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=DIR, **k)
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(("127.0.0.1", PORT), h)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
res = []
def check(n, ok, d=""):
    res.append(ok); print(("PASS " if ok else "FAIL ") + n + (" | " + str(d) if d else ""))

now = int(time.time()*1000)
seed = {"v":1,"updatedAt":now,"items":[
  {"id":"x1","text":"예전 메모(시점 없음) https://www.threads.com/share/_13v0Roie","tags":["콘텐츠소재"],"created":now-7200e3,"upd":now-7200e3,"done":False,"pinned":False},
  {"id":"x2","text":"내일 볼 메모","tags":["할일"],"created":now-3600e3,"upd":now-3600e3,"done":False,"pinned":False,"horizon":"tomorrow","horizonSetAt":now}],
  "deleted":{}}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, locale="ko-KR", color_scheme="dark")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.add_init_script("if(!localStorage.getItem('memo_inbox_order')) localStorage.setItem('memo_inbox_'+'order', %s)" % json.dumps(json.dumps(["x1","x2"])))
    pg.add_init_script("if(!localStorage.getItem('memo_inbox_item_x1')) localStorage.setItem('memo_inbox_item_x1', %s)" % json.dumps(json.dumps(seed["items"][0])))
    pg.add_init_script("if(!localStorage.getItem('memo_inbox_item_x2')) localStorage.setItem('memo_inbox_item_x2', %s)" % json.dumps(json.dumps(seed["items"][1])))
    pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="load"); pg.wait_for_timeout(600)
    check("미니앱: 콘솔 오류 0", not errs, errs[:3])
    txt = pg.inner_text("#feed")
    check("미니앱: 예전 메모 유지", "예전 메모" in txt and "내일 볼 메모" in txt, txt.replace("\n"," / ")[:80])
    check("미니앱: 카드에 시점 배지", pg.eval_on_selector_all(".hbadge","e=>e.map(x=>x.innerText.trim())") == ["내일"])
    check("미니앱: 시점 탭 바(전체+4시점)", pg.eval_on_selector_all("#hfilter .chip","e=>e.length") == 5,
          pg.eval_on_selector_all("#hfilter .chip","e=>e.length"))
    pg.evaluate("() => document.querySelector('#hpick .hbtn[data-h=\"month\"]').click()")
    pg.fill("#input", "한 달 뒤 볼 것"); pg.press("#input","Enter"); pg.wait_for_timeout(300)
    it = pg.evaluate("() => JSON.parse(localStorage.getItem('memo_inbox_item_' + JSON.parse(localStorage.getItem('memo_inbox_order'))[0]))")
    check("미니앱: 저장된 메모에 horizon", it.get("horizon") == "month", it)
    pg.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"month\"]').click()"); pg.wait_for_timeout(250)
    t2 = pg.inner_text("#feed")
    check("미니앱: 시점 필터 동작", "한 달 뒤 볼 것" in t2 and "예전 메모" not in t2, t2.replace("\n"," / ")[:60])
    pg.reload(wait_until="load"); pg.wait_for_timeout(500)
    t3 = pg.inner_text("#feed")
    check("미니앱: 새로고침 후에도 메모 유지", "한 달 뒤 볼 것" in t3 and "예전 메모" in t3, t3.replace("\n"," / ")[:60])
    # '전체' 탭으로 필터 해제
    pg.evaluate("() => document.querySelector('#hfilter .chip[data-hf=\"전체\"]').click()"); pg.wait_for_timeout(250)
    t4 = pg.inner_text("#feed")
    check("미니앱: 전체 탭으로 해제", "예전 메모" in t4 and "한 달 뒤 볼 것" in t4, t4.replace("\n"," / ")[:60])
    sw = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, w: innerWidth})")
    check("미니앱: 가로 넘침 없음", sw["sw"] <= sw["w"], sw)
    pg.screenshot(path="/workspace/downloads/memo_horizon_miniapp.png")
    ctx.close(); b.close()
httpd.shutdown()
print("%d/%d PASS" % (sum(res), len(res)))
raise SystemExit(0 if all(res) else 1)
