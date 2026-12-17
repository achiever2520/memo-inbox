"""메모 인박스 기기 간 동기화 검증 — v15: public.memo_inbox 테이블 단일 저장.

Supabase를 목(mock)으로 갈아 끼우고 기기 두 대(폰/노트북)를 흉내 내서
- 올린 메모가 다른 기기에서 실제로 내려오는지 (테이블이 유일한 원본인지)
- 기기에만 있던 메모가 지워지지 않고 테이블로 합쳐지는지
- auth.updateUser(user_metadata)를 절대 부르지 않는지 (0회)
- 테이블이 권한 오류(42501)면 메타데이터로 도망가지 않고 경고를 띄우며, 권한이 열리면 다시 시도하는지
- 예전 버전이 메타데이터에 남긴 스냅샷은 읽기 전용으로만 병합하는지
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
# 기기마다 다른 포트(=다른 origin)를 써서 localStorage는 분리하고,
# 렌더러 프로세스는 하나만 쓰게 한다(이 컨테이너는 렌더러 3개째부터 죽는다).
PORTS = list(range(8771, 8781))
BASE = os.environ.get("MEMO_BASE", "")   # 비우면 로컬, 지정하면 라이브 URL 검증
results = []

server = {"meta": {}, "table": {}, "writes": 0, "meta_writes": 0}


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def serve():
    handler = lambda *a, **kw: http.server.SimpleHTTPRequestHandler(*a, directory=HERE, **kw)
    socketserver.TCPServer.allow_reuse_address = True
    servers = []
    for port in PORTS:
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", port), handler)
        httpd.daemon_threads = True
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        servers.append(httpd)
    return servers


MOCK_JS = r"""
(function(){
  var STALE = __STALE_META__;          // 로그인 당시 토큰에 박혀 있던(옛날) user_metadata
  var TABLE_BROKEN = __TABLE_BROKEN__; // true면 테이블 권한 오류(42501)를 흉내
  function mkUser(meta){ return { id:"u1", email:"test@memo.test", user_metadata: Object.assign({}, meta||{}) }; }
  window.__setTableBroken = function(v){ TABLE_BROKEN = !!v; };

  var auth = {
    getSession: function(){
      return Promise.resolve({ data:{ session:{ access_token:"t", user: mkUser(STALE) } }, error:null });
    },
    onAuthStateChange: function(){ return { data:{ subscription:{ unsubscribe:function(){} } } }; },
    getUser: function(){
      return window.__readServer().then(function(st){ return { data:{ user: mkUser(st.meta) }, error:null }; });
    },
    // 이 함수가 불리면 그 자체가 실패다 — user_metadata에 메모를 쓰면 JWT가 비대해진다.
    updateUser: function(payload){
      window.__noteMetaWrite((payload && payload.data) || {});
      return Promise.resolve({ data:{ user: mkUser(STALE) }, error:null });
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
    server["meta_writes"] = 0


def read_server():
    return json.loads(json.dumps(server))


def merge_meta(d):
    server["meta_writes"] = server.get("meta_writes", 0) + 1
    m = server["meta"] or {}
    for k, v in (d or {}).items():
        m[k] = v
    server["meta"] = m
    return True


def read_table():
    return json.loads(json.dumps(server["table"].get("u1")))


def write_table(state):
    server["table"]["u1"] = json.loads(json.dumps(state))
    server["writes"] = server.get("writes", 0) + 1
    return True


def table_items():
    return ((server["table"].get("u1") or {}).get("items")) or []


_port_iter = {"n": 0}
FORCE_PORT = None   # 다른 검증 스크립트가 자기 서버 포트를 쓰고 싶을 때 지정


def new_device(target, stale_meta, table_broken=False, seed_items=None, errors=None, seed_rules=None):
    # target이 Context면 그 안에 페이지를 열고(포트로 저장소 분리), Browser면 기기마다 새 Context를 만든다.
    if hasattr(target, "new_context"):
        ctx = target.new_context(viewport={"width": 1180, "height": 900},
                                 locale="ko-KR", timezone_id="Asia/Seoul")
    else:
        ctx = target
    port = FORCE_PORT or PORTS[_port_iter["n"] % len(PORTS)]
    _port_iter["n"] += 1
    page = ctx.new_page()
    page.expose_binding("__readServer", lambda source: read_server())
    page.expose_binding("__noteMetaWrite", lambda source, d=None: merge_meta(d))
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
    page.goto(BASE or f"http://127.0.0.1:{port}/index.html", wait_until="load")
    page.wait_for_timeout(1200)
    return ctx, page


def feed_text(page):
    return page.eval_on_selector("#feed", "el => el.innerText")


def add_memo(page, text):
    page.fill("#input", text)
    page.press("#input", "Enter")
    page.wait_for_timeout(300)


def run(pw, httpd):
    # 컨테이너의 렌더러 프로세스 한도 때문에 기본값으로는 3번째 페이지가 죽는다
    browser = pw.chromium.launch(args=["--renderer-process-limit=2"])
    CTX = browser.new_context(viewport={"width": 1180, "height": 900},
                              locale="ko-KR", timezone_id="Asia/Seoul")
    errs_a, errs_b, errs_c, errs_d = [], [], [], []

    # ── 0. 서비스 워커 캐시 버전 ──
    if BASE:
        import urllib.request
        sw = urllib.request.urlopen(BASE.replace("index.html", "") + "sw.js", timeout=20).read().decode("utf-8")
        html = urllib.request.urlopen(BASE, timeout=20).read().decode("utf-8")
    else:
        sw = open(os.path.join(HERE, "sw.js"), encoding="utf-8").read()
        html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
    check("sw.js 캐시 버전 v15", 'memo-inbox-v15' in sw, sw.split("\n")[1])
    # 주석이 아닌 실제 호출이 남아 있지 않은지 (문자열 'auth.updateUser' 호출 형태)
    code_calls = [ln for ln in html.split("\n")
                  if "auth.updateUser(" in ln and not ln.strip().startswith("//")]
    check("코드에 auth.updateUser 호출 0곳", len(code_calls) == 0, code_calls[:2])

    # ── 1. 기기 A(폰): 메모 두 개 → 테이블 업로드 ──
    reset_server()
    _, a = new_device(CTX, stale_meta={}, errors=errs_a)
    add_memo(a, "아이폰에서 쓴 첫 메모")
    add_memo(a, "아이폰에서 쓴 두 번째 메모 #할일")
    a.wait_for_timeout(1800)
    check("A: 테이블에 2개 저장", len(table_items()) == 2, len(table_items()))
    check("A: user_metadata 쓰기 0회", server["meta_writes"] == 0, server["meta_writes"])
    check("A: 메타데이터 스냅샷 없음", "memo_inbox_items" not in (server["meta"] or {}),
          list((server["meta"] or {}).keys()))
    pill = a.eval_on_selector("#syncPill", "el => ({text: el.innerText, hidden: el.hidden})")
    check("A: 동기화 표시 노출", pill["hidden"] is False and "☁️" in pill["text"], pill)

    # ── 1-2. A에서 꼬리표 추가 → 테이블 스냅샷에 rules가 실림 ──
    a.click("#filters .chip.manage")
    a.wait_for_timeout(350)
    a.fill("#newTagName", "운동")
    a.fill("#newTagKw", "필라테스,헬스")
    a.click("#newTagAdd")
    a.wait_for_timeout(300)
    a.click("#tagsClose")
    a.wait_for_timeout(2000)
    srv_rules = (read_table() or {}).get("rules") or []
    check("A: 꼬리표 설정이 테이블로 올라감", any(r.get("key") == "운동" for r in srv_rules),
          [r.get("key") for r in srv_rules])
    check("A: rulesUpdatedAt도 함께 저장", bool((read_table() or {}).get("rulesUpdatedAt")),
          (read_table() or {}).get("rulesUpdatedAt"))
    check("A: 꼬리표 저장 뒤에도 메타데이터 쓰기 0회", server["meta_writes"] == 0, server["meta_writes"])

    # ── 2. 기기 B(노트북): 로그인 토큰에는 옛 메타데이터(빈 값)만 있다 ──
    _, b = new_device(CTX, stale_meta={}, errors=errs_b)
    b.wait_for_timeout(1500)
    txt = feed_text(b)
    check("B: 다른 기기 메모가 내려옴(테이블에서)", "아이폰에서 쓴 첫 메모" in txt and "두 번째 메모" in txt,
          txt.replace("\n", " / ")[:120])
    b_rules = b.evaluate("() => [...document.querySelectorAll('#filters .chip')].map(c => c.dataset.filter || '')")
    check("B: 다른 기기에서 만든 꼬리표도 내려옴", "운동" in b_rules, b_rules)

    # ── 3. 기기 B에서 추가 → 기기 A로 (동기화 표시 클릭 = 수동 동기화) ──
    add_memo(b, "노트북에서 쓴 메모")
    b.wait_for_timeout(1800)
    check("B: 업로드 후 테이블에 3개", len(table_items()) == 3, len(table_items()))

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
    check("B: 삭제가 테이블에 반영(2개)", len(table_items()) == 2, len(table_items()))

    a.click("#syncPill")
    a.wait_for_timeout(1600)
    txt_a2 = feed_text(a)
    check("A: 다른 기기에서 지운 메모가 사라짐", "아이폰에서 쓴 첫 메모" not in txt_a2,
          txt_a2.replace("\n", " / ")[:140])
    check("A: 지운 메모가 되살아나지 않음(테이블 2개 유지)", len(table_items()) == 2, len(table_items()))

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

    # 스크린샷 (합쳐진 타임라인) — C를 열기 전에 찍는다
    os.makedirs("/workspace/downloads", exist_ok=True)
    a.screenshot(path="/workspace/downloads/memo_inbox_sync_desktop.png")
    b.set_viewport_size({"width": 390, "height": 844})
    b.wait_for_timeout(400)
    b.screenshot(path="/workspace/downloads/memo_inbox_sync_mobile.png")

    # 앞 기기들을 닫아 둔다 — 열린 채로 두면 25초 자동 동기화가 서버를 다시 채워 다음 단계가 흔들리고,
    # 이 컨테이너에서는 렌더러 3개가 동시에 뜨면 죽는다.
    a.close()
    b.close()

    # ── 4. 기기에만 있던 메모가 지워지지 않고 테이블과 합쳐지는지 ──
    seed = [{"id": "seed1", "text": "로그인 전에 이 기기에만 있던 메모", "tags": ["아이디어"],
             "created": 1700000000000, "upd": 1700000000000, "done": False, "pinned": False}]
    _, c = new_device(CTX, stale_meta={}, seed_items=seed, errors=errs_c)
    c.wait_for_timeout(2000)
    txt_c = feed_text(c)
    check("C: 서버 메모 + 기기 메모 둘 다 표시",
          "노트북에서 쓴 메모" in txt_c and "로그인 전에 이 기기에만 있던 메모" in txt_c,
          txt_c.replace("\n", " / ")[:140])
    check("C: 기기 메모가 테이블로 합쳐짐(3개)", len(table_items()) == 3, len(table_items()))

    c.close()

    # ── 5. 테이블이 권한 오류(42501)면: 메타데이터로 도망가지 않고 경고, 권한 열리면 재시도 ──
    reset_server()
    _, d = new_device(CTX, stale_meta={}, table_broken=True, errors=errs_d)
    add_memo(d, "테이블이 막혀도 기기에는 저장되는 메모")
    d.wait_for_timeout(2000)
    check("D: 테이블 42501이어도 기기(localStorage)에는 저장",
          "테이블이 막혀도 기기에는 저장되는 메모" in feed_text(d))
    check("D: user_metadata로 대신 저장하지 않음(0회)", server["meta_writes"] == 0, server["meta_writes"])
    check("D: 메타데이터 스냅샷 없음", "memo_inbox_items" not in (server["meta"] or {}),
          list((server["meta"] or {}).keys()))
    pill_d = d.eval_on_selector("#syncPill", "el => el.innerText")
    check("D: 서버 저장 실패를 숨기지 않고 표시", "실패" in pill_d, pill_d)
    d_title = d.eval_on_selector("#syncPill", "el => el.title")
    check("D: 표시에 '눌러서 다시 시도' 안내", "다시 시도" in d_title, d_title)
    d_state = d.eval_on_selector("#accountState", "el => el.textContent")
    check("D: 계정 패널에 권한 확인 안내", "권한" in d_state, d_state)

    # 권한이 열리면 새로고침 없이 다음 동기화에서 살아나는지 (missing으로 굳지 않음)
    d.evaluate("window.__setTableBroken(false)")
    d.click("#syncPill")
    d.wait_for_timeout(2000)
    check("D: 권한 회복 뒤 재시도로 테이블 저장 성공", len(table_items()) == 1, len(table_items()))
    pill_d2 = d.eval_on_selector("#syncPill", "el => el.innerText")
    check("D: 회복 뒤 동기화됨 표시", "☁️" in pill_d2, pill_d2)
    check("D: 회복 뒤에도 메타데이터 쓰기 0회", server["meta_writes"] == 0, server["meta_writes"])

    # ── 5-2. 예전 스냅샷(rules 없음)이 메타데이터에 남아 있어도 읽기 전용으로만 병합 ──
    reset_server()
    server["meta"]["memo_inbox_items"] = {
        "v": 1, "updatedAt": 10,
        "items": [{"id": "old1", "text": "예전 스냅샷에서 온 메모", "tags": [], "created": 10, "upd": 10}],
        "deleted": {}
    }
    errs_f = []
    _, f = new_device(CTX, stale_meta={}, errors=errs_f,
                          seed_rules=[{"key": "운동", "color": "#0EA5E9", "bg": "#E5F6FE", "kw": {"필라테스": 3}}])
    f.wait_for_timeout(2200)
    txt_f = feed_text(f)
    check("F: 예전 스냅샷 메모를 받아옴", "예전 스냅샷에서 온 메모" in txt_f, txt_f.replace("\n", " / ")[:100])
    f_rules = f.evaluate("() => [...document.querySelectorAll('#filters .chip')].map(c => c.dataset.filter || '')")
    check("F: rules 없는 스냅샷이 와도 내 꼬리표 유지", "운동" in f_rules, f_rules)
    f_srv = (read_table() or {}).get("rules") or []
    check("F: 내 꼬리표를 테이블로 올림", any(r.get("key") == "운동" for r in f_srv), [r.get("key") for r in f_srv])
    check("F: 레거시 스냅샷을 읽어도 메타데이터 쓰기 0회", server["meta_writes"] == 0, server["meta_writes"])
    check("F 콘솔 오류 0", len(errs_f) == 0, errs_f[:3])
    f.close()

    # ── 6. 메모가 하나도 없어도 ☁️(수동 동기화)가 보이는지 ──
    d.close()
    reset_server()
    errs_e = []
    _, e = new_device(CTX, stale_meta={}, errors=errs_e)
    e.wait_for_timeout(1200)
    pill_e = e.eval_on_selector("#syncPill", "el => ({text: el.innerText, hidden: el.hidden})")
    check("E: 메모 0개·로그인만 해도 ☁️ 표시", pill_e["hidden"] is False and "☁️" in pill_e["text"], pill_e)
    e.click("#syncPill")
    e.wait_for_timeout(1200)
    toast_e = e.eval_on_selector("#toast", "el => el.innerText")
    check("E: 수동 동기화 토스트(최신)", "최신" in toast_e, toast_e)
    check("E 콘솔 오류 0", len(errs_e) == 0, errs_e[:3])
    check("E: 메타데이터 쓰기 누적 0회", server["meta_writes"] == 0, server["meta_writes"])

    # ── 7. 콘솔 오류 ──
    check("A 콘솔 오류 0", len(errs_a) == 0, errs_a[:3])
    check("B 콘솔 오류 0", len(errs_b) == 0, errs_b[:3])
    check("C 콘솔 오류 0", len(errs_c) == 0, errs_c[:3])
    check("D 콘솔 오류 0", len(errs_d) == 0, errs_d[:3])

    e.close()
    CTX.close()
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
