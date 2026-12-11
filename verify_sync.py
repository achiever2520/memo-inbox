"""메모 인박스 기기 간 동기화 검증.

Supabase를 목(mock)으로 갈아 끼우고 기기 두 대(폰/노트북)를 흉내 내서
- 올린 메모가 다른 기기에서 실제로 내려오는지 (getUser()로 서버 최신값을 보는지)
- 기기에만 있던 메모가 지워지지 않고 서버로 합쳐지는지
- 테이블 저장이 권한 오류로 실패해도 계정 데이터로 저장되는지
- 동기화 표시(☁️)를 누르면 수동 동기화가 도는지
를 확인한다.

실행:  python3 projects/memo-inbox/verify_sync.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8771
BASE = os.environ.get("MEMO_BASE", "")   # 비우면 로컬, 지정하면 라이브 URL 검증
results = []

server = {"meta": {}, "table": {}, "writes": 0}   # 가짜 Supabase 서버 상태 (user_id 하나만 씀)


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


MOCK_JS = r"""
(function(){
  var STALE = __STALE_META__;          // 로그인 당시 토큰에 박혀 있던(옛날) user_metadata
  var TABLE_BROKEN = __TABLE_BROKEN__; // true면 테이블 권한 오류(42501)를 흉내
  function mkUser(meta){ return { id:"u1", email:"test@memo.test", user_metadata: Object.assign({}, meta||{}) }; }

  var auth = {
    getSession: function(){
      return Promise.resolve({ data:{ session:{ access_token:"t", user: mkUser(STALE) } }, error:null });
    },
    onAuthStateChange: function(){ return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){
      return window.__readServer().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; });
    },
    updateUser: function(payload){
      return window.__mergeMeta((payload && payload.data) || {}).then(function(){
        return window.__readServer();
      }).then(function(st){
        STALE = st.meta;
        return { data:{ user: mkUser(st.meta) }, error:null };
      });
    },
    signOut: function(){ return Promise.resolve({ error:null }); },
    signInWithPassword: function(){ return Promise.resolve({ data:{ user:mkUser({}), session:{ user:mkUser({}) } }, error:null }); },
    signUp: function(){ return Promise.resolve({ data:{ user:mkUser({}), session:{ user:mkUser({}) } }, error:null }); },
    signInWithOAuth: function(){ return Promise.resolve({ data:{ url:"about:blank" }, error:null }); }
  };

  function tableApi(){
    var q = {
      eq: function(){ return q; },
      maybeSingle: function(){
        if (TABLE_BROKEN) return Promise.resolve({ data:null, error:{ code:"42501", message:"permission denied for table memo_inbox" } });
        return window.__readTable().then(function(st){ return { data: st ? { state: st } : null, error:null }; });
      },
      then: function(res, rej){ return q.maybeSingle().then(res, rej); }
    };
    return {
      select: function(){ return q; },
      upsert: function(row){
        if (TABLE_BROKEN) return Promise.resolve({ error:{ code:"42501", message:"permission denied for table memo_inbox" } });
        return window.__writeTable(row.state).then(function(){ return { error:null }; });
      }
    };
  }

  window.supabase = {
    createClient: function(){ return { auth: auth, from: function(){ return tableApi(); } }; }
  };
})();
"""


def reset_server():
    server["meta"] = {}
    server["table"] = {}
    server["writes"] = 0


def read_server():
    return json.loads(json.dumps(server))


def merge_meta(d):
    server["writes"] = server.get("writes", 0) + 1
    m = server["meta"] or {}
    for k, v in (d or {}).items():
        m[k] = v
    server["meta"] = m
    return True


def read_table():
    return json.loads(json.dumps(server["table"].get("u1")))


def write_table(state):
    server["table"]["u1"] = json.loads(json.dumps(state))
    return True


def new_device(browser, stale_meta, table_broken=False, seed_items=None, errors=None, seed_rules=None):
    ctx = browser.new_context(viewport={"width": 1180, "height": 900},
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.expose_binding("__readServer", lambda source: read_server())
    page.expose_binding("__mergeMeta", lambda source, d=None: merge_meta(d))
    page.expose_binding("__readTable", lambda source: read_table())
    page.expose_binding("__writeTable", lambda source, st=None: write_table(st))
    script = MOCK_JS.replace("__STALE_META__", json.dumps(stale_meta)) \
                    .replace("__TABLE_BROKEN__", "true" if table_broken else "false")
    page.add_init_script(script)
    if seed_items or seed_rules:
        st = {"v": 1, "updatedAt": max([i["upd"] for i in (seed_items or [])] or [0]),
              "items": seed_items or [], "deleted": {}}
        if seed_rules is not None:
            st["rules"] = seed_rules
            st["rulesUpdatedAt"] = seed_rules and 5 or 0
        page.add_init_script(
            "localStorage.setItem('memo_inbox_v1', %s)" % json.dumps(json.dumps(st))
        )
    page.route("**cdn.jsdelivr.net/**",
               lambda route: route.fulfill(status=200, content_type="application/javascript", body=""))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.goto(BASE or f"http://127.0.0.1:{PORT}/index.html", wait_until="load")
    page.wait_for_timeout(1200)
    return ctx, page


def feed_text(page):
    return page.eval_on_selector("#feed", "el => el.innerText")


def add_memo(page, text):
    page.fill("#input", text)
    page.press("#input", "Enter")
    page.wait_for_timeout(300)


def run(pw, httpd):
    browser = pw.chromium.launch()
    errs_a, errs_b, errs_c, errs_d = [], [], [], []

    # ── 0. 서비스 워커 캐시 버전 ──
    if BASE:
        import urllib.request
        sw = urllib.request.urlopen(BASE.replace("index.html", "") + "sw.js", timeout=20).read().decode("utf-8")
    else:
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
    check("sw.js 캐시 버전 v11", 'memo-inbox-v11' in sw, sw.split("\n")[1])

    # ── 1. 기기 A(폰): 메모 두 개 → 서버 업로드 ──
    reset_server()
    ctx_a, a = new_device(browser, stale_meta={}, errors=errs_a)
    add_memo(a, "아이폰에서 쓴 첫 메모")
    add_memo(a, "아이폰에서 쓴 두 번째 메모 #할일")
    a.wait_for_timeout(1800)
    st = read_server()
    meta_items = (st["meta"].get("memo_inbox_items") or {}).get("items", [])
    table_items = ((st["table"].get("u1") or {}).get("items")) or []
    check("A: 계정 데이터에 2개 저장", len(meta_items) == 2, len(meta_items))
    check("A: 테이블에도 2개 저장(독립 실행)", len(table_items) == 2, len(table_items))
    pill = a.eval_on_selector("#syncPill", "el => ({text: el.innerText, hidden: el.hidden})")
    check("A: 동기화 표시 노출", pill["hidden"] is False and "☁️" in pill["text"], pill)

    # ── 1-2. A에서 꼬리표 추가 → 서버 스냅샷에 rules가 실림 ──
    a.click("#filters .chip.manage")
    a.wait_for_timeout(350)
    a.fill("#newTagName", "운동")
    a.fill("#newTagKw", "필라테스,헬스")
    a.click("#newTagAdd")
    a.wait_for_timeout(300)
    a.click("#tagsClose")
    a.wait_for_timeout(2000)
    st = read_server()
    srv_rules = (st["meta"].get("memo_inbox_items") or {}).get("rules") or []
    check("A: 꼬리표 설정이 서버로 올라감", any(r.get("key") == "운동" for r in srv_rules), [r.get("key") for r in srv_rules])
    check("A: rulesUpdatedAt도 함께 저장",
          bool((st["meta"].get("memo_inbox_items") or {}).get("rulesUpdatedAt")),
          (st["meta"].get("memo_inbox_items") or {}).get("rulesUpdatedAt"))

    # ── 2. 기기 B(노트북): 로그인 토큰에는 옛 메타데이터(빈 값)만 있다 ──
    ctx_b, b = new_device(browser, stale_meta={}, errors=errs_b)
    b.wait_for_timeout(1500)
    txt = feed_text(b)
    check("B: 다른 기기 메모가 내려옴", "아이폰에서 쓴 첫 메모" in txt and "두 번째 메모" in txt,
          txt.replace("\n", " / ")[:120])
    b_rules = b.evaluate("() => [...document.querySelectorAll('#filters .chip')].map(c => c.dataset.filter || '')")
    check("B: 다른 기기에서 만든 꼬리표도 내려옴", "운동" in b_rules, b_rules)

    # ── 3. 기기 B에서 추가 → 기기 A로 (동기화 표시 클릭 = 수동 동기화) ──
    add_memo(b, "노트북에서 쓴 메모")
    b.wait_for_timeout(1800)
    st = read_server()
    check("B: 업로드 후 서버에 3개",
          len((st["meta"].get("memo_inbox_items") or {}).get("items", [])) == 3,
          len((st["meta"].get("memo_inbox_items") or {}).get("items", [])))

    a.click("#syncPill")
    a.wait_for_timeout(1500)
    txt_a = feed_text(a)
    check("A: 동기화 표시 클릭 → 새 메모 1개 내려옴", "노트북에서 쓴 메모" in txt_a,
          txt_a.replace("\n", " / ")[:140])
    toast = a.eval_on_selector("#toast", "el => el.innerText")
    check("A: 수동 동기화 토스트", "불러왔어요" in toast or "최신" in toast, toast)

    # ── 3-2. 기기 B에서 삭제 → 기기 A에도 반영(되살아나지 않음) ──
    b.click("article.item:has-text('아이폰에서 쓴 첫 메모') button.more")
    b.wait_for_timeout(500)
    b.click("#delBtn")
    b.wait_for_timeout(250)
    b.click("#delBtn")
    b.wait_for_timeout(2200)
    st = read_server()
    b_items = (st["meta"].get("memo_inbox_items") or {}).get("items", [])
    check("B: 삭제가 서버에 반영(2개)", len(b_items) == 2, len(b_items))

    a.click("#syncPill")
    a.wait_for_timeout(1600)
    txt_a2 = feed_text(a)
    check("A: 다른 기기에서 지운 메모가 사라짐", "아이폰에서 쓴 첫 메모" not in txt_a2,
          txt_a2.replace("\n", " / ")[:140])
    check("A: 지운 메모가 되살아나지 않음(서버 2개 유지)",
          len((read_server()["meta"].get("memo_inbox_items") or {}).get("items", [])) == 2,
          len((read_server()["meta"].get("memo_inbox_items") or {}).get("items", [])))

    # ── 3-3. 자동 재확인(포커스)이 불필요한 업로드를 반복하지 않는지 ──
    before_writes = server["writes"]
    for _ in range(3):
        a.evaluate("window.dispatchEvent(new Event('focus'))")
        a.wait_for_timeout(700)
    check("A: 자동 재확인에서 불필요한 업로드 반복 없음", server["writes"] == before_writes,
          (before_writes, server["writes"]))

    # ── 3-4. 꼬리표 이름 수정도 기기 사이로 건너가는지 ──
    b.click("#filters .chip.manage")
    b.wait_for_timeout(350)
    b.click('#tagsList .tagrow[data-key="운동"] [data-act="edit"]')
    b.wait_for_timeout(250)
    b.fill("#tagsList .tagrow.editing .t-name", "운동루틴")
    b.click('#tagsList .tagrow.editing [data-act="save"]')
    b.wait_for_timeout(400)
    b.click("#tagsClose")
    b.wait_for_timeout(1800)
    a.click("#syncPill")
    a.wait_for_timeout(1600)
    a_rules = a.evaluate("() => [...document.querySelectorAll('#filters .chip')].map(c => c.dataset.filter || '')")
    check("A: 다른 기기에서 바꾼 꼬리표 이름이 내려옴", "운동루틴" in a_rules and "운동" not in a_rules, a_rules)

    # ── 4. 기기에만 있던 메모가 지워지지 않고 서버와 합쳐지는지 ──
    seed = [{"id": "seed1", "text": "로그인 전에 이 기기에만 있던 메모", "tags": ["아이디어"],
             "created": 1700000000000, "upd": 1700000000000, "done": False, "pinned": False}]
    ctx_c, c = new_device(browser, stale_meta={}, seed_items=seed, errors=errs_c)
    c.wait_for_timeout(2000)
    txt_c = feed_text(c)
    st = read_server()
    srv_items = (st["meta"].get("memo_inbox_items") or {}).get("items", [])
    check("C: 서버 메모 + 기기 메모 둘 다 표시",
          "노트북에서 쓴 메모" in txt_c and "로그인 전에 이 기기에만 있던 메모" in txt_c,
          txt_c.replace("\n", " / ")[:140])
    check("C: 기기 메모가 서버로 합쳐짐(3개)", len(srv_items) == 3, len(srv_items))

    # 스크린샷 (기기 B — 합쳐진 타임라인)
    os.makedirs("/workspace/downloads", exist_ok=True)
    a.screenshot(path="/workspace/downloads/memo_inbox_sync_desktop.png")
    b.set_viewport_size({"width": 390, "height": 844})
    b.wait_for_timeout(400)
    b.screenshot(path="/workspace/downloads/memo_inbox_sync_mobile.png")

    # 앞 기기들을 닫아 둔다 — 열린 채로 두면 25초 자동 동기화가 서버를 다시 채워 다음 단계가 흔들림
    for ctx in (ctx_a, ctx_b, ctx_c):
        ctx.close()

    # ── 5. 테이블이 권한 오류여도 계정 데이터로 저장 ──
    reset_server()
    ctx_d, d = new_device(browser, stale_meta={}, table_broken=True, errors=errs_d)
    add_memo(d, "테이블이 막혀도 저장되는 메모")
    d.wait_for_timeout(2000)
    st = read_server()
    d_meta = (st["meta"].get("memo_inbox_items") or {}).get("items", [])
    d_table = st["table"].get("u1")
    check("D: 테이블 42501이어도 계정 데이터에 저장", len(d_meta) == 1, len(d_meta))
    check("D: 테이블에는 안 씀", d_table is None, d_table)
    pill_d = d.eval_on_selector("#syncPill", "el => el.innerText")
    check("D: 실패로 표시되지 않음", "실패" not in pill_d, pill_d)
    d_title = d.eval_on_selector("#syncPill", "el => el.title")
    check("D: 표시에 '눌러서 지금 동기화' 안내", "눌러서 지금 동기화" in d_title, d_title)

    # ── 5-2. 예전 스냅샷(rules 없음)이 와도 안전한지 ──
    reset_server()
    server["meta"]["memo_inbox_items"] = {
        "v": 1, "updatedAt": 10,
        "items": [{"id": "old1", "text": "예전 스냅샷에서 온 메모", "tags": [], "created": 10, "upd": 10}],
        "deleted": {}
    }
    errs_f = []
    ctx_f, f = new_device(browser, stale_meta={}, errors=errs_f,
                          seed_rules=[{"key": "운동", "color": "#0EA5E9", "bg": "#E5F6FE", "kw": {"필라테스": 3}}])
    f.wait_for_timeout(2200)
    txt_f = feed_text(f)
    check("F: 예전 스냅샷 메모를 받아옴", "예전 스냅샷에서 온 메모" in txt_f, txt_f.replace("\n", " / ")[:100])
    f_rules = f.evaluate("() => [...document.querySelectorAll('#filters .chip')].map(c => c.dataset.filter || '')")
    check("F: rules 없는 스냅샷이 와도 내 꼬리표 유지", "운동" in f_rules, f_rules)
    f_srv = (read_server()["meta"].get("memo_inbox_items") or {}).get("rules") or []
    check("F: 내 꼬리표를 서버로 올림", any(r.get("key") == "운동" for r in f_srv), [r.get("key") for r in f_srv])
    check("F 콘솔 오류 0", len(errs_f) == 0, errs_f[:3])
    ctx_f.close()

    # ── 6. 메모가 하나도 없어도 ☁️(수동 동기화)가 보이는지 ──
    ctx_d.close()
    reset_server()
    errs_e = []
    ctx_e, e = new_device(browser, stale_meta={}, errors=errs_e)
    e.wait_for_timeout(1200)
    pill_e = e.eval_on_selector("#syncPill", "el => ({text: el.innerText, hidden: el.hidden})")
    check("E: 메모 0개·로그인만 해도 ☁️ 표시", pill_e["hidden"] is False and "☁️" in pill_e["text"], pill_e)
    e.click("#syncPill")
    e.wait_for_timeout(1200)
    toast_e = e.eval_on_selector("#toast", "el => el.innerText")
    check("E: 수동 동기화 토스트(최신)", "최신" in toast_e, toast_e)
    check("E 콘솔 오류 0", len(errs_e) == 0, errs_e[:3])

    # ── 7. 콘솔 오류 ──
    check("A 콘솔 오류 0", len(errs_a) == 0, errs_a[:3])
    check("B 콘솔 오류 0", len(errs_b) == 0, errs_b[:3])
    check("C 콘솔 오류 0", len(errs_c) == 0, errs_c[:3])
    check("D 콘솔 오류 0", len(errs_d) == 0, errs_d[:3])

    for ctx in (ctx_e,):
        ctx.close()
    browser.close()


def main():
    if not BASE:
        serve()
    with sync_playwright() as pw:
        run(pw, None)
    ok = sum(1 for _, o, _ in results if o)
    print("\n%d/%d PASS" % (ok, len(results)))
    if ok != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
