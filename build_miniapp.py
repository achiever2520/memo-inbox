"""웹 버전(projects/memo-inbox/index.html)에서 피클 미니앱 버전(mini-apps/memo-inbox/index.html)을 만든다.

미니앱은 외부 CDN·Supabase를 쓸 수 없으므로(페이지가 네트워크에서 끊겨 있음)
저장 계층만 localStorage(항목마다 다른 키)로 바꾸고, 로그인 UI를 걷어낸다.
디자인·자동 분류 엔진·화면 조작은 웹 버전과 같은 코드를 그대로 쓴다.

실행:  python3 projects/memo-inbox/build_miniapp.py
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, "index.html")
OUT_DIR = os.path.join(ROOT, "mini-apps", "memo-inbox")
OUT = os.path.join(OUT_DIR, "index.html")


def cut(text, start_marker, end_marker, repl=""):
    """start_marker가 있는 줄의 시작부터 end_marker가 있는 줄의 시작까지를 repl로 바꾼다.
    start 줄 앞에 '/* ═══' 같은 장식 주석 첫 줄이 있으면 그것도 함께 지운다."""
    i = text.index(start_marker)
    i = text.rfind("\n", 0, i) + 1
    prev_start = text.rfind("\n", 0, max(0, i - 1)) + 1
    prev = text[prev_start:i].strip()
    if prev.startswith("/*") and set(prev[2:].strip()) <= set("═─"):
        i = prev_start
    j = text.index(end_marker, i)
    j = text.rfind("\n", 0, j) + 1
    prevj_start = text.rfind("\n", 0, max(0, j - 1)) + 1
    prevj = text[prevj_start:j].strip()
    if prevj.startswith("/*") and set(prevj[2:].strip()) <= set("═─"):
        j = prevj_start  # 다음 섹션의 장식 주석은 남긴다
    return text[:i] + repl + text[j:]


def remove_line(text, needle):
    out = []
    for line in text.split("\n"):
        if needle in line:
            continue
        out.append(line)
    return "\n".join(out)


STORAGE = r'''/* ══════════════════════════════════════════════════════════════
   2. 상태 · 저장 — 미니앱은 이 기기 저장소에 항목마다 따로 저장
   ══════════════════════════════════════════════════════════════ */
var PREFIX = "memo_inbox_";
var K_ORDER = PREFIX + "order";
var K_RULES = PREFIX + "rules";
var K_GOALS = PREFIX + "goals";
var state = { items:[], updatedAt:0, deleted:{}, rules:null, rulesUpdatedAt:0, goals:defaultGoals() };
var filter = "전체", query = "";
var freshId = null, editingId = null, pendingDelete = 0;

function uid(){
  return Date.now().toString(36) + Math.random().toString(36).slice(2,8);
}
function safeParse(s, fb){ try { return JSON.parse(s) || fb; } catch(e){ return fb; } }
function itemKey(id){ return PREFIX + "item_" + id; }

function loadLocal(){
  var ids = safeParse(localStorage.getItem(K_ORDER), []);
  var items = [];
  (Array.isArray(ids) ? ids : []).forEach(function(id){
    var it = safeParse(localStorage.getItem(itemKey(id)), null);
    if (it && it.id && typeof it.text === "string") items.push(it);
  });
  state.items = items;
  state.updatedAt = state.items.reduce(function(m, it){ return Math.max(m, it.upd || it.created || 0); }, 0);
  var r = safeParse(localStorage.getItem(K_RULES), null);
  if (r && Array.isArray(r.rules)){
    state.rules = sanitizeRules(r.rules);
    state.rulesUpdatedAt = r.rulesUpdatedAt || 0;
  } else {
    state.rules = defaultRules();
    state.rulesUpdatedAt = 0;
  }
  useRules(state.rules);
  // 🎯 목표·이번 주 한 문장은 메모와 다른 키에 따로 저장한다
  var gg = safeParse(localStorage.getItem(K_GOALS), null);
  state.goals = sanitizeGoals(gg && gg.goals ? gg.goals : null);
}

function saveLocal(){
  try {
    var prev = safeParse(localStorage.getItem(K_ORDER), []);
    var keep = {};
    state.items.forEach(function(it){
      keep[it.id] = 1;
      localStorage.setItem(itemKey(it.id), JSON.stringify(it));
    });
    (Array.isArray(prev) ? prev : []).forEach(function(id){
      if (!keep[id]) localStorage.removeItem(itemKey(id));
    });
    localStorage.setItem(K_ORDER, JSON.stringify(state.items.map(function(i){ return i.id; })));
    localStorage.setItem(K_RULES, JSON.stringify({ rules: state.rules, rulesUpdatedAt: state.rulesUpdatedAt || 0 }));
    localStorage.setItem(K_GOALS, JSON.stringify({ goals: state.goals }));
  } catch(e){ /* 저장소가 막혀 있으면 메모리로만 동작 */ }
}

function maybeSync(){}
function pullRemote(){}

'''

AUTH = r'''/* ── 인증 (미니앱에는 로그인이 없어요) ── */
function renderAuth(){}
function openAuth(){}
function closeAuth(){}
function setAuthMode(){}
function msg(){}
function humanizeAuthError(m){ return String(m || ""); }

'''

COPY = r'''function copyText(text){
  // 미니앱 화면에서는 navigator.clipboard가 막혀 있어, 글자를 직접 선택해 복사할 수 있게 보여 준다
  var box = document.getElementById("copyText");
  if (!box) return;
  box.textContent = text;
  closeSheets();
  setTimeout(function(){ openSheet(document.getElementById("copySheet")); }, 240);
}

'''

BOOT = r'''loadLocal();
bind();
render();
setSendState();
updateHint();
paintDraftStar();
if (window.innerWidth > 760) setTimeout(function(){ inputEl.focus(); }, 140);
})();
</script>
'''


def main():
    html = open(SRC, encoding="utf-8").read()

    # ── head ──
    html = html.replace('<html lang="ko">', '<html lang="ko" data-wide>')
    html = html.replace("<title>성취자 인박스 — 생각나는 대로 던지는 곳</title>",
                        "<title>성취자 인박스</title>")
    html = html.replace('생각나는 대로 한 줄 던지면 알아서 꼬리표가 붙는 초고속 메모 인박스. 폰과 노트북이 실시간으로 이어집니다.',
                        '생각나는 대로 한 줄 던지면 알아서 꼬리표가 붙는 초고속 메모 인박스.')
    html = html.replace('<meta property="og:title" content="성취자 인박스">', "")
    html = html.replace('<meta property="og:description" content="던지면 알아서 분류되는 초고속 메모 인박스">', "")
    html = html.replace('<meta property="og:type" content="website">', "")
    for line in ['<link rel="manifest" href="manifest.json">',
                 '<link rel="icon" href="favicon-32.png" sizes="32x32">',
                 '<link rel="apple-touch-icon" href="apple-touch-icon-180.png">',
                 '<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/dist/umd/supabase.js" defer></script>',
                 '<meta name="apple-mobile-web-app-capable" content="yes">',
                 '<meta name="apple-mobile-web-app-status-bar-style" content="default">',
                 '<meta name="apple-mobile-web-app-title" content="성취자 인박스">']:
        html = html.replace(line + "\n", "")
        html = html.replace(line, "")

    # ── 헤더: 로그인·동기화 표시 제거 ──
    html = cut(html, '<button type="button" class="sync-pill" id="syncPill" hidden',
               '<button class="top-btn round" id="searchBtn"')
    html = html.replace('<button type="button" class="sync-pill" id="syncPill" hidden aria-label="지금 동기화" title="지금 동기화"></button>\n', "")
    html = cut(html, '<button class="top-btn" id="authBtn"', "</header>",
               "</header>")

    # ── 게스트 안내·로그인 모달 제거 ──
    html = cut(html, '<div class="guest-note" id="guestNote" hidden>', "</section>")
    html = cut(html, "<!-- 로그인 모달 -->", '<div class="toast"')

    # ── 미니앱 푸터(피클에게 정리 부탁) ──
    footer = '''<footer class="mi-foot">
  <a class="mi-prompt" href="prompt:메모 인박스에 쌓인 메모 중 #할일만 골라서 오늘 할 일로 정리해줘">🗂 쌓인 메모 정리, 피클에게 맡기기</a>
  <span>메모는 이 미니앱에 저장돼요 · 폰에서 바로 열려요</span>
</footer>

'''
    html = html.replace('<div class="scrim" id="scrim"></div>', footer + '<div class="scrim" id="scrim"></div>')
    html = html.replace("</style>", '''.mi-foot{max-width:1160px;margin:8px auto 0;padding:20px 18px calc(10px + var(--safe-b));text-align:center;display:flex;flex-direction:column;gap:6px}
.mi-prompt{display:inline-block;align-self:center;background:var(--accent-weak);color:var(--accent-ink);font-size:13px;font-weight:800;border-radius:12px;padding:11px 16px;text-decoration:none}
.mi-foot span{font-size:11.5px;color:var(--sub);font-weight:600}
</style>''')

    # ── 도움말: 동기화 문구 교체 ──
    html = html.replace('로그인하면 폰·노트북이 같은 계정으로 이어져요. 로그인 전 메모는 로그인할 때 합쳐집니다. 헤더의 ☁️를 누르면 지금 바로 맞춰요.',
                        '메모는 이 미니앱에 저장돼서, 피클을 열면 언제든 그대로 있어요.')

    # ── JS: 복사는 클립보드 대신 '직접 선택해 복사' 시트로 ──
    html = cut(html, "function copyText(text){", "/* ── 시트 ── */", COPY)

    # ── JS: 저장 계층 교체 ──
    html = cut(html, "   2. 상태 · 저장", "   3. 렌더링", STORAGE)
    # ── JS: 인증 계층 교체 ──
    html = cut(html, "/* ── 인증 ── */", "/* ── 토스트 ── */", AUTH)
    # ── JS: 인증 이벤트 제거 ──
    html = cut(html, '  document.getElementById("authBtn").addEventListener', "  // 키보드")
    # ── JS: 다른 기기 동기화 제거 ──
    html = cut(html, "  // 다른 기기에서 바뀐 내용", "  // 규칙 목록")
    # ── JS: 부팅부 교체 ──
    start = html.index("loadLocal();\nbind();")
    end = html.index("})();\n</script>") + len("})();\n</script>")
    html = html[:start] + BOOT.rstrip("\n") + html[end:]

    # Escape 키 처리에서 사라진 로그인 모달 참조 제거 (앞뒤에 다른 검사가 있어도 줄 단위로 교체)
    html = html.replace(
        '      if (authOpen()) closeAuth();\n'
        '      else if (document.getElementById("scrim").classList.contains("open")) closeSheets();',
        '      if (document.getElementById("scrim").classList.contains("open")) closeSheets();')
    html = html.replace(
        '      if (document.getElementById("authModal").classList.contains("open")) closeAuth();\n'
        '      else if (document.getElementById("scrim").classList.contains("open")) closeSheets();',
        '      if (document.getElementById("scrim").classList.contains("open")) closeSheets();')
    # 미니앱에는 로그인 모달이 없다 — 있지도 않은 요소를 찾지 않게
    html = html.replace(
        'function authOpen(){ var el = document.getElementById("authModal"); return !!(el && el.classList.contains("open")); }',
        'function authOpen(){ return false; }')

    os.makedirs(OUT_DIR, exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)

    # 남아 있으면 안 되는 것들 확인
    for bad in ["supabase", "authModal", "authUser", "sbClient", "cdn.jsdelivr", "http://", "https://"]:
        if bad in html:
            print("WARN 아직 남아 있음:", bad)
    print("wrote", OUT, len(html), "bytes")


if __name__ == "__main__":
    main()
