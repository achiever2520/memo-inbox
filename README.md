# 성취자 인박스 — 생각나는 대로 던지는 곳

카톡 '나에게 보내기'처럼 아무 생각이나 한 줄 던지면, **한국어 규칙으로 꼬리표를 자동으로 붙여** 날짜별 타임라인에 쌓아 주는 초고속 메모 인박스.
폰(사파리 홈 화면 추가)과 노트북(브라우저)에서 같은 계정으로 이어지고, 로그인 없이도 이 기기에는 그대로 저장된다.

- **웹(PWA)**: `projects/memo-inbox/` (이 폴더)
- **피클 미니앱**: `mini-apps/memo-inbox/index.html` — 이 폴더의 `index.html`에서 `build_miniapp.py`로 생성 (외부 CDN·Supabase 없이 기기 저장소만 사용)

## 기능

| 영역 | 내용 |
| --- | --- |
| 입력 | 화면을 열면 입력창에 바로 커서. `Enter` 저장, `Shift+Enter` 줄바꿈. 줄 첫머리에서 **`[` 한 글자만 치면 바로 체크박스 `☐`** 로 바뀌고(닫는 `]`는 습관처럼 눌러도 무시), **`1. `로 시작해 Enter를 누르면 다음 줄에 `2. `** 가 자동으로 들어간다(번호만 남기고 Enter 한 번 더 → 번호 지우고 빠져나옴). 입력하는 동안 **어떤 꼬리표로 담길지 미리 보여 줌**. 720px 이상(데스크톱·맥북)에서는 메모칸이 **150px**로 넉넉하고, 오른쪽 아래 모서리를 끌면 `45vh`까지 직접 늘리고 줄일 수 있다(끈 높이는 그대로 유지) |
| 이번 주 한 문장 | 헤더 아래 **얇은 배너**에 이번 주 꼭 기억할 한 문장을 고정한다. 누르면 그 자리에서 입력(Enter·바깥 클릭으로 저장, Esc는 취소, ✕로 지우기). 메모와 분리된 `state.goals.weekly`에 저장되고 기기 간에 동기화된다 |
| Now or Never | 시점을 **내일·일주일**로 둔 메모 중 **작성 후 72시간**이 지난 것을 상단 **`NOW OR NEVER` 슬림 배너**로 모아 보여 준다(건수 + 대표 메모 + 시점). 팝업으로 화면을 가로막지 않고, 누르면 그 메모가 열리며 ✓로 바로 완료할 수 있다. 해당 메모가 없으면 배너는 숨는다 |
| 🎯 목표 | 헤더 **🎯 목표** 하나로 **9단계 목표**와 **최근 1년 실행 항목(상태·진행률 0~100%·상황 메모)** 을 적고 고친다. 첫 화면은 그대로 단순하고, 목표는 메모와 완전히 분리된 `state.goals`에 저장·동기화된다(닫기만 하면 반영 안 됨, 저장을 눌러야 반영) |
| 자동 분류 | 태그를 안 써도 낱말·문맥으로 1~2개 자동 부착. 직접 `#태그`를 쓰면 그 태그로 등록(7개 분류에 맞는 말은 자동 정규화, 예: `#쇼핑` → `#쇼핑·생활`) |
| 꼬리표 관리 | 상단 필터 줄 끝 **🏷️ 꼬리표 관리**(도움말 시트에서도) → 새 꼬리표 추가(이름 + 자동 분류 낱말), 기존 꼬리표 이름·낱말 수정(기본 7종도 수정 가능), 삭제, 기본값 복원. 메모는 지우지 않고, 삭제한 꼬리표가 달린 메모의 꼬리표도 그대로 둔다 |
| 분류 7종 | `#할일` `#콘텐츠소재` `#깨달음` `#아이디어` `#사업·B2B` `#쇼핑·생활` `#감정·일기` — 처음 값이고, 직접 만든 꼬리표가 필터 탭·편집 시트에 바로 붙는다 |
| 시점 | 입력 카드 안 **언제 볼까**(내일 · 일주일 · 한 달 · 5년 뒤)로 이 메모를 언제 다시 볼지 한 번에 고른다(다시 누르면 해제). 카드의 시점 배지를 누르면 내일→일주일→한 달→5년 뒤→해제로 바로 바뀌고, 편집 시트에서도 고를 수 있다 |
| 시점별 보기 | **메모 목록 맨 위 시점 탭 바**(전체 · 내일 · 일주일 · 한 달 · 5년 뒤 + 개수, 회색 트랙의 세그먼트 탭)로 그 시점의 메모만 모아 본다. 왼쪽 사이드바는 꼬리표·통계만 남아 서로 섞이지 않고, 꼬리표 필터와 함께 걸러지며, 시점을 고른 메모는 꼬리표와 상관없이 카드 동그라미로 바로 끝낼 수 있다 |
| 목록 | 오늘/어제/날짜별 타임라인, 📌 고정 그룹, 완료한 메모는 흐리게 취소선 |
| 조작 | `⋯` 시트에서 내용 수정 · 꼬리표 추가/해제 · 고정 · 복사 · 삭제(두 번 눌러 확인), `#할일`은 카드 왼쪽 동그라미로 완료 체크 |
| 체크박스 | 저장된 메모 카드에서 `☐`를 **눌러 `☑`로 토글**(다시 누르면 해제, `upd` 갱신 → 기기 간 동기화). 고치기 시트에도 **체크 항목** 줄이 따로 보여 거기서도 토글된다(저장을 누르면 반영) |
| ⭐ 중요 | 카드 오른쪽 아래 **☆를 한 번 누르면 ⭐**로 바뀝니다(다시 누르면 해제). 별을 단 메모는 카드가 따뜻한 금색 테두리·배경으로 눈에 띄고, 입력창의 **중요** 칩과 고치기 시트의 **중요 표시**에서도 달 수 있습니다. 상단 필터 줄의 **⭐ 중요 개수** 칩을 누르면 별 표시한 메모만 모아 보고, 꼬리표·시점 필터와 함께 걸립니다 |
| ✓ 완료됨 | 카드를 완료하면 하단에 **`✓ 끝냈어요` + `[되돌리기]`** 토스트가 4.5초 떠서, 잘못 눌렀을 때 한 번에 원래대로 돌립니다(Now or Never 배너의 ✓도 같음). 필터 줄의 **`✓ 완료됨 (N)`** 칩을 누르면 끝낸 메모만 모여 보이고, 카드 왼쪽 채워진 ✓를 다시 누르면 그 자리에서 되살아납니다. 끝낸 메모에는 꼬리표와 상관없이 늘 ✓ 동그라미가 보입니다 |
| 이어 붙이기 | 같은 꼬리표의 메모가 이미 있으면 **저장 버튼(또는 Enter)을 누른 순간에만** “이어서 합칠까요?” 확인 시트가 뜹니다(적는 중에는 아무것도 묻지 않음). 기존 메모 미리보기 + 지금 쓴 내용을 보여 주고 **이 메모에 합치기**(줄바꿈으로 이어 붙이고 꼬리표·사진 4장까지·⭐ 표시 유지) 또는 **새 메모로 저장**을 고릅니다. 닫으면 입력한 내용은 그대로 남아 고쳐 쓸 수 있어요 |
| 스와이프 | 카드를 **왼쪽으로 밀면 삭제**(뒤에 빨간 🗑 삭제 막, 90px 이상 밀고 떼면 삭제 + 6초 동안 **되돌리기**), **오른쪽으로 밀면 ⭐ 중요**가 켜지고 꺼집니다(70px). 세로로 먼저 움직이면 절대 가로채지 않고 그냥 스크롤합니다(`|dx| > 14` + `|dx| > |dy| × 1.4`일 때만). 시트가 열려 있으면 동작하지 않아요 |
| 사진 | 복사한 사진을 입력창·고치기 본문에 **Ctrl/⌘+V**로 붙이거나 🖼 버튼·드래그앤드롭으로 담기. 긴 변 1000px·품질 0.78(WebP 우선)로 자동 압축해 메모당 4장까지(장당 data URL 15만 자 이내). 입력 중 썸네일·`×` 빼기, 카드에 썸네일, 누르면 확대 보기(여러 장이면 ‹ ›), **사진만 담아도 저장** |
| 단축키 | **⌥(Option)+1~4** 시점(내일·일주일·한 달·5년 뒤) · **⌥0** 해제 · 고치기에서 **⌥P** 고정, **⌘/Ctrl+Enter** 바로 저장. 입력칸 밖에서는 숫자 1~4·0. 헤더 **⌨**(넓은 화면)에서 단축키를 직접 바꾸고 기본값으로 되돌리기 — 설정은 메모 데이터와 분리된 `memo_inbox_shortcuts_v1`에 저장 |
| 검색 | 헤더 🔍 또는 `/` 키. 본문·꼬리표 동시 검색 |
| 바로 쓰기 (FAB) | 화면 **오른쪽 아래 동그란 연필 버튼**(56px, `env(safe-area-inset-bottom)` 반영). **어느 스크롤 위치·검색 중·시점 필터 상태**에서든 누르면 **바로 쓰기 시트**가 열리고 입력창에 **즉시 커서**가 간다 — iOS는 화면 안 2px 프록시(`#iosFocusProxy`)로 사용자 제스처 안에서 키보드 세션을 열고, 시트를 애니메이션 없이 화면 안에 놓은 뒤(강제 리플로우) 같은 동기 콜스택에서 입력칸으로 포커스를 넘겨 **키보드가 곧바로 올라온다**(`Enter` 저장 · `Shift+Enter` 줄바꿈 · `Esc`/닫기). 담기 전에 어떤 꼬리표로 담길지 상단 입력창과 같은 규칙으로 미리 보여 주고, 저장은 같은 `addMemo()` 경로를 쓴다. **상단 입력창에 쓰던 글·사진·⭐·시점은 그대로 남는다.** 시트가 열린 동안 FAB는 숨고, 모바일은 **화면 위쪽 둥근 카드**(iOS 키보드가 올라와도 입력칸·꼬리표·버튼이 다 보이게 `visualViewport` 높이·offsetTop에 맞춤), 데스크톱은 화면 가운데 모달. 헤더 오른쪽 위 **파란 원형 ✓**를 누르면 스크롤 없이 바로 담고 닫는다 |
| 동기화 | Supabase 로그인 — **카카오로 1초 시작**(`#FEE500`, OAuth) 또는 이메일 로그인. 기기 간 항목 단위 병합(삭제 기록 포함), **꼬리표 설정(`rules`·`rulesUpdatedAt`)도 함께** 동기화 — 마지막으로 고친 쪽을 따른다. 창을 다시 보면 자동 최신화. 헤더의 **☁️를 누르면 즉시 수동 동기화** |
| 설치 | `manifest.json` + 서비스 워커 → 아이폰·안드로이드 홈 화면, PC 크롬 앱 설치 |
| 테마 | 라이트/다크 자동, 390px 폰 1단 · 1024px 이상 2단(입력+필터 / 타임라인) 반응형 |
| 모바일 | 앱 안에서 **확대되지 않습니다**(`user-scalable=no`·`touch-action`·핀치/제스처 차단, 입력칸 16px 이상). 시트·모달이 열리면 **뒤 페이지가 전혀 움직이지 않습니다**(body position:fixed + 스크롤 위치 복원, 스크림·시트 `overscroll-behavior`로 고무줄 차단) |
| 시트 | 폰은 아래에서 올라오는 바텀시트, 넓은 화면(720px 이상)은 화면 정중앙의 세로 모달 카드(가로 560px, 최대 88vh/820px — 본문 칸은 200px부터 모서리를 끌어 조절). **메모 고치기·바로 쓰기 시트 헤더는 스크롤해도 고정(sticky)**이고, 헤더 오른쪽 위 **파란 원형 ✓ 저장 버튼**(`aria-label="저장"` — 아래 저장/담기 버튼과 같은 저장 핸들러)으로 꼬리표·시점·중요표시를 고치다 스크롤하지 않고 바로 저장·닫기. 모바일에서 키보드가 올라오면 visualViewport(높이·offsetTop)에 맞춰 시트가 키보드 위 가시영역 안에 머문다 |

## 파일

| 파일 | 역할 |
| --- | --- |
| `index.html` | 앱 전체(HTML·CSS·JS 인라인). 자동 분류 엔진 포함 |
| `manifest.json` | PWA 설치 정보 |
| `sw.js` | 서비스 워커(앱 껍데기 캐시, 화면은 네트워크 우선) |
| `icon.svg`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon-180.png`, `favicon-32.png` | 아이콘 |
| `make_icons.py` | 아이콘 재생성(PIL) |
| `verify.py` | 모바일 390×844 · 데스크톱 1280×800 자동 검증(입력→자동 태그→필터→검색→완료→고정→수정→삭제→새로고침) |
| `verify_sync.py` | Supabase 목(mock)으로 기기 두 대를 흉내 낸 동기화 검증 — 다른 기기 메모 내려오기, 기기 데이터 보존, 꼬리표 설정 양방향 동기화, rules 없는 예전 스냅샷 호환, 테이블 권한 오류 폴백, ☁️ 수동 동기화 |
| `verify_horizon.py` | 시점 기능·모바일 가로 넘침 검증 — 예전 메모(시점 없음) 보존, 시점 고르기→저장→시점별 필터→카드 배지 순환→편집 시트→새로고침 유지, 390×844·1440×900 넘침 0, 시점이 기기 간에 병합되는지 |
| `verify_star_merge.py` | ⭐ 중요 표시(카드·입력창·시트·필터·새로고침 유지·폭 안 밀림) · 저장할 때 “이어서 합칠까요?”(본문·꼬리표·사진·⭐ 보존, 새 메모로 저장, 적는 중엔 안 뜸, 닫으면 입력 유지) · 모바일 배경 스크롤 잠금 · 확대 금지(meta·touch-action·16px) · 카드 스와이프(← 삭제·되돌리기, → ⭐, 세로 스크롤 무간섭, 시트 열림 중 무동작) · 기기 두 대 병합 · 미니앱 판본 검증 |
| `verify_tags.py` | 꼬리표 관리 검증 — 필터 줄 진입, 새 꼬리표(운동/필라테스,헬스) 추가 → 자동 분류, 이름·낱말 수정(기본 꼬리표 포함), 삭제해도 메모 보존, 기본값 복원, 새로고침 유지, 콘솔 오류 0 |
| `verify_media_keys.py` | 사이드바 여백(1440·1280·390) · 사진 붙여넣기/첨부/드래그앤드롭/확대 보기/사진만 저장 · 단축키(⌥1~4·⌥P·⌘↵·입력칸 밖 숫자·Esc 두 번·단축키 바꾸기/새로고침 유지/기본값 복원) 검증 |
| `verify_modal.py` | 넓은 화면 중앙 모달 검증 — 1440×900에서 편집·꼬리표 관리·도움말·복사 시트가 화면 정중앙 세로 카드(560px, 최대 88vh/820px, 모서리 22px)인지, 편집 본문이 200px 이상·45vh까지 `resize:vertical`인지, 719↔720px 경계, 모바일 390×844 바텀시트 유지, 로그인 모달 중앙 정렬, 닫힌 시트가 클릭을 가로채지 않는지 |
| `verify_v10.py` | v10 검증 — 필기체 브랜드(내장 폰트 실제 로드) · 이번 주 한 문장 · 🎯 목표(9단계·1년 진행률) · `[` 즉시 체크박스/카드 토글 · `1.` 자동 번호 · Now or Never 72시간 배너 · 미분류 UI 없음 · v9 데이터 보존·기기 두 대 병합 · 390/414/1280/1440 넘침 · 미니앱 |
| `verify_fab.py` | FAB·바로 쓰기 시트 검증 70개 — 390/1280/360에서 56px 원형·우측 하단 고정·가려짐 없음(elementFromPoint), 스크롤·검색 중 열림, 자동 포커스, Enter 저장, **iOS 키보드 390×480·visualViewport(높이 480·offsetTop 30) 시뮬레이션에서 시트·입력칸·꼬리표·담기·상단 ✓ 모두 가시영역 안**, **메모 고치기·바로 쓰기 우측 상단 ✓ 저장(스크롤 없이 즉시 저장·닫힘)**, **메모 고치기 헤더 sticky**, 상단 초안 보존, 새로고침 뒤 메모·꼬리표·목표 보존, 콘솔 오류 0 |
| `verify_live_v13.py` | 배포 라이브 URL에서 v13 항목 검증 12개 — HTTP 200·sw v13, 390×844 상단 카드·상단 ✓ 저장·헤더 sticky, 390×480 키보드 가시영역, visualViewport 480 mock, 스크린샷 `downloads/memo-inbox-fab/live_*.png` |
| `verify_mkt_consent.py` | v16 검증 42개 — 광고성 정보 수신 동의: 모달 체크박스 문구·기본 미선택·'내용 보기', 💬 카톡 채널 버튼(`pf.kakao.com/_xjxcBMG`) 위치·href, 로그인 전 임시 플래그(`mi_mkt_consent_pending`), 로그인 직후 `state.marketingConsent/marketingConsentAt/email` 자동 저장(Supabase **스텁** — 실제 DB 안 건드림), 토글 OFF, 다른 기기의 늦은 OFF 병합, 39건 보존, `updateUser` 호출 0, 미동의 안내 1회, 라이브 렌더·콘솔 에러 0 |
| `verify_ios_keyboard.py` | FAB 클릭 **동기 콜스택**에서 iOS 키보드가 즉시 뜨는지 검증 29개 — 프록시(`#iosFocusProxy`) 스타일·탭 미가로챔, 클릭 핸들러 마지막 시점에 `activeElement === quickText`·시트가 뷰포트 안·`.instant`(transition 0s), 대기 0ms 재확인, iOS visualViewport(480·offsetTop 30) 가시영역, 데스크톱 중앙 모달, 저장·닫기 뒤 포커스 정리·프록시 글자 누수 0, 데이터 보존, 콘솔 에러 0 |
| `verify_undo_done.py` | 완료 `[되돌리기]` 토스트(4.5초·버튼·upd 갱신·Now or Never ✓) · `✓ 완료됨` 모아보기(개수·필터 조합·카드에서 되살리기·빈 화면 안내) · 기존 메모·꼬리표·목표 100% 보존 · 5해상도 넘침 · 미니앱 |
| `make_preview.py` | `downloads/memo_inbox_preview.png` 미리보기 생성 |
| `build_miniapp.py` | 이 페이지에서 피클 미니앱 버전을 생성 |

## 계정·저장 (Supabase)

- 프로젝트: `https://bdppkxapsetbbjjpqmah.supabase.co` (훅팟과 같은 프로젝트, publishable key는 `index.html`의 `SB_KEY`)
- `@supabase/supabase-js@2`(jsDelivr) 로드 후 이메일+비밀번호 로그인/회원가입. CDN·오프라인이면 **게스트 모드**로 그대로 동작(localStorage).
- **저장소는 `public.memo_inbox` 테이블 하나** (2026-12-17 v15 — `auth.updateUser` 저장 경로 **완전 제거**)
  - `pushRemote()`는 `public.memo_inbox` upsert만 한다. 성공하면 `☁️ 동기화됨`, 실패하면 `⚠️ 저장 실패`(+ `accountState`에 권한 안내). 테이블이 아예 없는 오류(`42P01`·`PGRST205`)만 `tableState="missing"`으로 확정하고, 권한(42501)·네트워크 오류는 **다음 동기화에서 다시 시도**한다.
  - ⛔ `auth.updateUser({ data:{ memo_inbox_items } })`는 쓰지 않는다. 계정 메타데이터는 JWT에 그대로 실려 117KB까지 비대해졌고, 그 토큰이 HTTP 헤더 한도를 넘겨 같은 프로젝트의 `my-finance` 로그인이 `Failed to fetch` / Cloudflare `400 Request Header Or Cookie Too Large`로 막혔다(2026-12-17).
- 로그인 시 `public.memo_inbox`의 `state`를 읽어 로컬과 **항목 단위로 병합**(`id`별 최신 `upd`, 삭제는 90일 tombstone). 예전 버전이 `user_metadata`에 남긴 스냅샷은 **읽기 전용**으로만 병합에 참여하고, 이 앱은 그쪽에 절대 쓰지 않는다.
- 이 기기에만 있는 메모가 있으면 병합 결과를 서버로 다시 올린다. 창이 다시 보일 때·25초마다 확인하고, 헤더의 **☁️를 누르면 즉시 pull+push** 후 토스트로 결과를 알려 준다.
- 2026-12-03 확인: 이메일 로그인 켜짐, **가입 즉시 로그인**(`mailer_autoconfirm: true`), **카카오 제공자 켜짐**, Google 제공자는 꺼짐.
- 2026-12-17 확인: `public.memo_inbox`는 `authenticated`에 권한이 **없었고**(`42501`), 사용자가 SQL Editor에서 아래 GRANT·RLS를 실행해 열었다. anon 역할은 여전히 막혀 있다(로그인 필수).

```sql
-- 테이블 저장을 쓰려면 (Supabase 대시보드 → SQL Editor, 2026-12-17 사용자 실행 완료)
grant select, insert, update, delete on public.memo_inbox to authenticated;
alter table public.memo_inbox enable row level security;
drop policy if exists "own memo select" on public.memo_inbox;
create policy "own memo select" on public.memo_inbox for select using (auth.uid() = user_id);
drop policy if exists "own memo insert" on public.memo_inbox;
create policy "own memo insert" on public.memo_inbox for insert with check (auth.uid() = user_id);
drop policy if exists "own memo update" on public.memo_inbox;
create policy "own memo update" on public.memo_inbox for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
```

### 카카오 로그인 (2026-12-03 추가)

- 로그인 모달 최상단에 `카카오로 1초 시작`(`#FEE500`) 버튼 → `supabase.auth.signInWithOAuth({ provider:'kakao', options:{ redirectTo:'https://achiever2520.github.io/memo-inbox/' } })`, 그 아래 `또는 이메일로` 구분선 → 기존 로그인/회원가입 탭.
- 취소하거나 실패해서 `#error=…`로 돌아오면 모달을 다시 열어 한국어로 안내하고 해시는 지운다(`handleOAuthReturn`).
- **Supabase 대시보드 Authentication → URL Configuration → Redirect URLs**에 `https://achiever2520.github.io/memo-inbox/**`가 있어야 로그인 후 이 페이지로 돌아온다(없으면 `Site URL`로 떨어진다).

### `memo_inbox` 테이블 (이제 유일한 저장소 — 필수)

```sql
create table if not exists public.memo_inbox (
  user_id uuid primary key references auth.users(id) on delete cascade,
  state jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.memo_inbox enable row level security;
create policy "own memo select" on public.memo_inbox for select using (auth.uid() = user_id);
create policy "own memo insert" on public.memo_inbox for insert with check (auth.uid() = user_id);
create policy "own memo update" on public.memo_inbox for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
```

## 배포 (GitHub Pages / Vercel 등 정적 호스팅)

**라이브**: https://achiever2520.github.io/memo-inbox/ — 저장소 `achiever2520/memo-inbox`(public), `main`·`gh-pages` 두 브랜치에 같은 내용이 올라가 있고 Pages는 `gh-pages` 루트를 서빙한다(2026-12-17 v16 광고성 정보 수신 동의 체크·DB 저장·💬 카톡 채널 버튼 `2dabb7f` / 같은 날 v15 user_metadata 저장 제거·테이블 전용 / 2026-12-16 v13 iOS 키보드·상단 ✓ 저장 `81d0ca8` / 같은 날 v12 우측 하단 FAB·바로 쓰기 `6b1a5e0` / 2026-12-12 v11 완료 [되돌리기]·`✓ 완료됨` `72a6123` / 2026-12-11 v10 성취자 인박스 / 2026-12-09 메모칸 확대·시점 탭 바 분리 `840e5d5` / 같은 날 사진·단축키·여백 `5a5e5ee`·`1369aec` / 꼬리표 관리 / 넓은 화면 중앙 모달 `c28f8f9` / 그 전 2026-12-08 기기 간 동기화 수정 `2cb602e`).

**폰트**: 헤더 워드마크는 [Nanum Brush Script](https://fonts.google.com/specimen/Nanum+Brush+Script)(SIL Open Font License 1.1)에서 `성취자 인박스` 여섯 글자만 `pyftsubset`으로 잘라(base64 woff) `index.html`의 `@font-face`에 심었다. 글자를 더 쓰려면:

```bash
curl -sL -o NanumBrushScript-Regular.ttf https://github.com/google/fonts/raw/main/ofl/nanumbrushscript/NanumBrushScript-Regular.ttf
pyftsubset NanumBrushScript-Regular.ttf --text="성취자 인박스" --flavor=woff --output-file=brand.woff --no-hinting
base64 -w0 brand.woff   # → @font-face src:url(data:font/woff;base64,…)
```

`sw.js`·`manifest.json`이 `./` 기준 상대 경로라서 하위 경로 배포도 된다.

```bash
# 예: GitHub Pages (저장소 이름은 사은 님 결정)
git init && git add -A && git commit -m "메모 인박스 v1"
git remote add origin https://github.com/achiever2520/<저장소>.git
git push -u origin main && git push origin main:gh-pages
```

배포 후 URL을 폰 사파리에서 열고 **공유 → 홈 화면에 추가**. 아이콘·이름이 잡히고, 열면 앱처럼 전체 화면으로 뜬다.

## 검증 결과 (2026-12-17 — v16: 광고성 정보(마케팅) 수신 동의 체크·DB 저장 · 💬 카톡 채널 버튼)

- **로그인 모달** 카카오 버튼 **위**에 체크박스 — `[선택] 성취자의 유용한 콘텐츠 인사이트·무료자료·강의 소식 받기 (광고성 정보 수신 동의)` + **`내용 보기`**(수집 항목 이메일·이름 / 목적 신규 기능·무료자료·강의 소식 / 철회 시까지 / 정보통신망법 제50조). **기본 미선택**, 필수 아님.
- **💬 성취자들 카톡 채널 추가하고 무료자료 받기** — 체크박스 아래에 `https://pf.kakao.com/_xjxcBMG`(새 창·`rel="noopener"`) 버튼. 로그인 모달과 계정 패널 두 곳.
- **로그인 전 체크 → 로그인 직후 자동 저장**: `localStorage('mi_mkt_consent_pending')='1'`에 두었다가 로그인(카카오 OAuth 복귀 포함) 직후 `state.marketingConsent=true`·`marketingConsentAt`(ISO)·`email`을 채워 **`public.memo_inbox.state`(JSONB)에 업로드**. 저장 뒤 플래그는 지운다.
- **언제든 ON/OFF** — 계정 패널 체크박스. 끄면 `false`·`email=""`로 저장되고, `mergeSnapshots`·`snapDiffers`가 **마지막으로 바꾼 시각이 늦은 쪽**을 따른다(다른 기기에서 끈 값도 따라옴).
- **미동의자 안내** — 로그인 직후 미동의면 토스트 + **받기** 버튼이 기기당 한 번(`mi_mkt_prompt_v1`).
- **데이터 보존** — `memo_inbox_v1` 키·스키마·메모 그대로. 동의 필드가 없는 예전 스냅샷은 `false`로만 읽는다. `auth.updateUser`는 계속 쓰지 않음.
- **캐시 버스팅** — `sw.js?v=16`, 캐시 `memo-inbox-v16`.
- **검증** — `verify_mkt_consent.py` **42/42 PASS** (로컬 8792 + 라이브), 스크린샷 `downloads/memo-inbox-v16-consent/`.

## 검증 결과 (2026-12-17 — v15: `auth.updateUser` 제거, `memo_inbox` 테이블 전용)

사은 님 요청: **"메모 인박스가 user_metadata에 저장해서 JWT가 100KB+로 커지고, 같은 Supabase 프로젝트를 쓰는 my-finance까지 `Failed to fetch`로 죽는다 — 메타데이터 저장을 없애고 테이블만 쓰게 해 달라."**

- **원인**: `pushRemote()`가 ① 테이블 upsert와 함께 ② `auth.updateUser({ data:{ memo_inbox_items } })`를 무조건 호출했다. 계정 메타데이터는 access token(JWT) claim에 그대로 실려 메모 39건 기준 **117,714바이트**까지 커졌고, 그 토큰이 헤더 한도를 넘겨 같은 프로젝트 앱의 로그인·REST가 끊겼다(실제 토큰 147,399바이트, Cloudflare `400 Request Header Or Cookie Too Large`).
- **수정**:
  - `pushRemote()`에서 `updateUser` 호출을 **완전히 삭제**. 저장은 `public.memo_inbox` upsert 하나만. 실패는 숨기지 않고 `⚠️ 저장 실패`(title: "… · 눌러서 다시 시도") + 계정 패널 "⚠️ 서버 저장이 막혀 있어요 — Supabase memo_inbox 권한 확인 필요"로 표시.
  - `tableState` 고정(`missing`) 제거 — 테이블이 없는 오류(`42P01`·`PGRST205`)만 확정, **권한(42501)·네트워크 오류는 다음 동기화에서 재시도**해 권한을 나중에 열어도 새로고침 없이 살아난다.
  - `pullRemote()`는 테이블 최우선, 예전 버전이 `user_metadata`에 남긴 스냅샷은 **읽기 전용** 병합으로만 유지(쓰기 없음).
  - `memo_inbox_v1` 로컬 키·기존 39건·꼬리표(`memo_inbox_shortcuts_v1`)·UI/UX·단축키는 손대지 않았다. `sw.js` 캐시 `memo-inbox-v15`.
- **권한 선행 작업**: `public.memo_inbox`는 `authenticated` 권한이 없어(`42501`) 사용자가 SQL Editor에서 GRANT·RLS 6줄을 실행했다(위 "계정·저장" 절). 임시 테스트 계정으로 실행 전 `42501` → 실행 후 통과를 확인.
- **검증** (모두 PASS)
  - `verify_sync.py` **43/43** — 테이블만 저장, **`updateUser` 호출 0회**, 메타데이터 스냅샷 0바이트, 기기 2대 메모·꼬리표·삭제 전파, 기기에만 있던 메모 합치기, 42501일 때 메타데이터로 도망가지 않고 경고 후 **권한 회복 시 재시도 성공**, 레거시 메타데이터 읽기 전용 병합, 콘솔 오류 0.
  - 회귀: `verify_v10` **143/143**, `verify_star_merge` **166/166**, `verify_horizon` **45/45**, `verify_fab` **70/70**, `verify` **28/28**, `verify_modal` **51/51**, `verify_tags` **40/40**, `verify_media_keys` **96/96**, `verify_undo_done` **87/87**, `verify_ios_keyboard` **29/29**.
  - 라이브(`https://achiever2520.github.io/memo-inbox/`) Playwright: 콘솔 에러 0, 메모 작성·새로고침 유지, `index.html`에 `auth.updateUser(` 호출 0곳.
- **실제 계정 라이브 로그인 검증** (`scratch/verify_live_login_v15.py`, 13/13 PASS) — `user_metadata.memo_inbox_items` 정리 직후 실제 세션(JWT **21,218바이트**, 이전 147,399)으로 라이브 페이지에 접속해 ①테이블에서 기존 **39건**이 내려오고 ②검증 메모를 쓰면 테이블이 **40건**이 되고 ③새로고침 뒤에도 40건 ④삭제하면 원래 39건 id 그대로 복구, ⑤페이지가 `PATCH /auth/v1/user`를 **0회** 호출, ⑥콘솔 에러 0.
- **주의 — 구버전 탭이 남아 있으면 메타데이터가 다시 찬다**: 배포 뒤에도 12/15자 옛 상태(`goals:null`)를 든 v14 탭/PWA가 25초마다 `updateUser`로 `memo_inbox_items`(141KB)를 되살리는 것을 관측했다(그 클라이언트는 `tableState`가 `missing`으로 고정된 채 테이블을 보지 않는다). **메모 인박스를 완전히 닫고 다시 열면**(맥은 `Cmd+Shift+R`) v15가 받아져 멈춘다. 그 뒤 `user_metadata.memo_inbox_items`를 정리하면 24KB(`content_inbox_state`만)로 유지된다. 백업: `downloads/memo_inbox_state_backup_20261217_pre_v15.json`(테이블 행 전체) · `downloads/supabase_user_metadata_memo_inbox_20261217_prepurge.json`(메타데이터 스냅샷).

## 검증 결과 (2026-12-16 — v14: FAB를 누르면 iOS 키보드가 즉시 올라오게)

사은 님 요청: **"FAB(연필) 누르면 키보드가 바로 안 올라와서 한 번 더 눌러야 한다"**.

- **원인**: `#quickSheet`는 닫혀 있을 때 `transform: translateY(-115%)`로 화면 밖에 있고 `transition .26s`가 걸려 있다. 열자마자 `ta.focus()`를 해도 첫 프레임에는 아직 화면 밖이라 iOS WebKit이 가상 키보드 오픈을 거부했고, `setTimeout(..., 230)`은 사용자 제스처 밖이라 역시 키보드를 올리지 못했다.
- **수정**: `<body>` 맨 앞에 화면 안 고정 2px 투명 입력 프록시 `#iosFocusProxy`(`position:fixed; top:0; left:0; width:2px; height:2px; opacity:.001; font-size:16px; pointer-events:none; tabindex="-1"`)를 두고, `openQuickWrite()`가 클릭 핸들러의 **같은 동기 콜스택**에서 ① 프록시 포커스로 키보드 세션 열기 → ② `openSheet(sheet, true)`로 `.instant`(transition 0s) + `.open`을 붙여 첫 프레임부터 화면 안에 → ③ `void ta.offsetHeight` 강제 동기 리플로우 → ④ `ta.focus({preventScroll:true})`로 실제 입력칸에 포커스 이전, 순서로 동작한다. 230ms `setTimeout` 의존은 제거하고 포커스가 늦게 잡히는 경우만 250ms에 한 번 재시도한다.
- **안전망**: 프록시에 글자가 들어오면(포커스 이전이 늦은 경우) 그 글자를 `#quickText`로 옮기고 `input` 이벤트를 발생시킨 뒤 다시 포커스를 준다 — 키 입력이 사라지지 않는다.
- **정리**: `closeSheets()`(= 담기·닫기·Esc·저장 후)에서 `dropSheetFocus()`로 시트 안 포커스·프록시 포커스를 정리해 키보드가 확실히 내려간다. `.instant`는 두 프레임 뒤 제거해 다른 시트의 열림 애니메이션은 그대로다.
- **데이터 보존**: `memo_inbox_v1` 키·스키마·`addMemo`·`mergeSnapshots`·동기화 로직은 손대지 않았다.
- `sw.js` 캐시 `memo-inbox-v14`. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update` 완료.

**검증**
- 신규 `verify_ios_keyboard.py` **29/29** — `#fabWrite` 클릭 핸들러의 **동기 콜스택 마지막**(앱 핸들러 뒤에 등록한 리스너로 측정, setTimeout·rAF 이전)에 이미 `document.activeElement.id === 'quickText'`이고 시트가 `rect.top >= 0 && rect.bottom <= innerHeight`·`visibility:visible`·`transition-duration:0s`(=`instant`)임을 확인. 클릭 직후 **대기 0ms**에서도 동일, iOS visualViewport(높이 480·offsetTop 30) 시뮬레이션에서 시트·헤더·입력칸·힌트·닫기·담기·상단 ✓가 30~510px 안, 데스크톱 1280×800 중앙 모달 560px, 저장·닫기 뒤 포커스 잔류 0·프록시 글자 누수 0, 새로고침 뒤 메모 4개·꼬리표·목표 보존, 콘솔 에러 0.
- 회귀: `verify_fab.py` **70/70**, `verify.py` **28/28**, `verify_v10.py` **142/142**, `verify_star_merge.py` **166/166**, `verify_undo_done.py` **87/87**, `verify_modal.py` **51/51**, `verify_horizon.py` **45/45**, `verify_tags.py` **40/40**, `verify_media_keys.py` **96/96**, `verify_sync.py` **33/33**(sw v14 기대값으로 수정).

## 검증 결과 (2026-12-16 — v13: 바로 쓰기 상단 카드·iOS 키보드 가림 수정 + 헤더 우측 상단 ✓ 저장)

사은 님 요청: **"바로 쓰기 창이 iOS 키보드에 가려진다"** + **"메모 고치기 시트에서 스크롤 내리지 않고 저장할 수 있게 우측 상단에 체크(✓) 저장 버튼"**.

- **모바일 상단 카드**: 720px 미만에서 `#quickSheet`를 바텀시트(`bottom:0`) 대신 화면 위쪽 둥근 카드(`top: calc(var(--vv-top) + max(12px, env(safe-area-inset-top)))`, `left/right:10px`, 모서리 20px)로 띄운다. 입력칸 `#quickText` 높이는 모바일 96~120px(autoGrow 상한 120px).
- **iOS visualViewport 대응**: `window.visualViewport`의 `height`·`offsetTop`을 읽어 CSS 변수 `--vv-h`·`--vv-top`로 시트에 전달. 바로 쓰기 시트는 `max-height: calc(var(--vv-h) - safe-top - 12px)`로 보이는 영역 안에 머물고, 메모 고치기 시트는 열려 있을 때 `bottom: var(--vv-kb)`(키보드 높이) + `max-height: min(90dvh, var(--vv-h) - 12px)`로 키보드 바로 위까지만 차지한다. `visualViewport resize/scroll`·`window resize`·`orientationchange`마다 다시 맞춘다.
- **헤더 우측 상단 ✓ 저장**: `메모 고치기`(`#editSaveTop`)와 `바로 쓰기`(`#quickSaveTop`) 시트 헤더 오른쪽 위에 파란 원형 44px ✓ 버튼(`aria-label="저장"`). 각각 기존 `saveEdit`·`submitQuickWrite` 핸들러를 그대로 호출하고, 아래 `닫기`/`담기`·`저장` 버튼도 유지. `메모 고치기` 헤더(`.sheet-head`)는 `position:sticky; top:0`으로 스크롤해도 ✓가 항상 보인다.
- **데이터 보존**: `memo_inbox_v1` 키·스키마·`mergeSnapshots`·`addMemo`·`saveEdit` 저장 경로는 바꾸지 않았다(화면·배치만 변경).
- `sw.js` 캐시 `memo-inbox-v13`. 배포 커밋 `81d0ca8` — `main`·`gh-pages` 동일. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update` 완료.

**검증 (전부 통과)**
- `verify_fab.py` **70/70** — 기존 33개 + 키보드 390×480(시트 상단 카드, 헤더·입력창·꼬리표·닫기/담기·상단 ✓ 가시영역 안·elementFromPoint 가림 0, 입력창 96~120px), visualViewport mock(높이 480 → 시트 0~480 안, offsetTop 30 → 30~510 안으로 따라 이동, 480에서 메모 고치기 시트가 0~480 안·헤더 ✓ sticky), 390×844 상단 ✓(바로 쓰기·메모 고치기) 저장·닫힘·데이터 보존, 데스크톱 상단 ✓·sticky.
- 회귀: `verify.py` **28/28**, `verify_v10.py` **142/142**, `verify_undo_done.py` **87/87**, `verify_star_merge.py` **166/166**, `verify_modal.py` **51/51**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_sync.py` **33/33**(sw 캐시 v13 확인으로 수정), `verify_media_keys.py` **96/96**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**.
- 라이브: `verify_live_v13.py` **12/12**, `verify_live.py` **38/38** — HTTP 200·sw v13, 390×844·390×480·visualViewport 480에서 모두 통과.
- 스크린샷: `downloads/memo-inbox-fab/` — `memo_fab_ios_keyboard_390x480.png` · `memo_fab_ios_vv_edit_390x480.png` · `memo_head_save_quick_mobile.png` · `memo_head_save_edit_sticky_mobile.png` · `live_mobile_390x844.png` · `live_edit_sticky_390x844.png` · `live_keyboard_390x480.png` · `live_vv_mock_390x480.png`

## 검증 결과 (2026-12-16 — v12: 우측 하단 글쓰기(FAB) · 바로 쓰기 시트)

사은 님 요청: **"우측 하단에 동그라미 글쓰는 버튼 있어서 그거 누르면 바로 글 쓸 수 있게"**.

- **FAB**: 오른쪽 아래 **56px 원형**(`--accent` 파랑, 연필 아이콘), `env(safe-area-inset-bottom)` 반영. 모바일 390·360, 데스크톱 1280, 인박스·대시보드 어느 화면, 맨 아래로 스크롤한 상태, 검색창이 열린 상태에서도 **`elementFromPoint`가 FAB를 잡는다**(가려짐 0).
- **바로 쓰기 시트**: 누르면 기존 시트 인프라(`openSheet`)로 열리고 **입력창에 즉시 커서**(iOS는 클릭 제스처 안에서 `focus()`, 230ms 뒤 한 번 더). `Enter` 저장 · `Shift+Enter` 줄바꿈 · `Esc`/닫기로 닫힘. 담기 전에 **상단 입력창과 같은 규칙**(`computeTags()`·`tagStyle()`)으로 `#꼬리표` 미리보기가 나온다.
- **저장 경로**: `addMemo()` 그대로 → `state.items` 스키마·`memo_inbox_v1` 키·`saveLocal()`·`maybeSync()`·`mergeSnapshots()` **한 줄도 바꾸지 않았다**. 시트에서 담은 메모도 상단 입력창에서 담은 메모와 필드가 완전히 같다.
- **초안 보존**: FAB로 담을 때 상단 입력창에 쓰던 글·붙인 사진·⭐·시점을 잠깐 떼어 두었다가 그대로 되돌린다(검증: `상단에 쓰다 만 글` 유지).
- 시트가 열린 동안 FAB는 `opacity:0 / pointer-events:none`, 뒤 페이지는 스크롤 잠금. 모바일은 아래에서 올라오는 시트, 데스크톱은 화면 가운데 모달(560px급).

**검증 (전부 로컬 통과)**
- 신규 `verify_fab.py` **33/33** — FAB 기하(56×56·fixed·우측/하단 8~34px·가려짐 없음) 390/1280/360, 스크롤·검색 중 열림, 자동 포커스, 자동 꼬리표 미리보기가 상단 입력창과 동일, Enter 저장·Esc·닫기, 상단 초안 보존, 새로고침 뒤 메모 6개·고정·완료·이번 주 한 문장·9단계 목표 그대로, 콘솔 오류 0.
- 회귀: `verify.py` **28/28**, `verify_v10.py` **142/142**, `verify_undo_done.py` **87/87**, `verify_star_merge.py` **166/166**, `verify_modal.py` **51/51**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_sync.py` **33/33**(sw 캐시 v12 확인으로 수정), `verify_media_keys.py` **96/96**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**.
- `sw.js` 캐시 `memo-inbox-v12`. 배포 커밋 `6b1a5e0`(기능) — `main`·`gh-pages` 동일.
- 미니앱(`mini-apps/memo-inbox/index.html`)도 `build_miniapp.py`로 같은 화면을 다시 만들고 `mini-app update`로 올렸다(저장 값은 그대로).
- 스크린샷: `downloads/memo-inbox-fab/memo_fab_mobile.png` · `memo_fab_mobile_sheet.png` · `memo_fab_desktop.png` · `memo_fab_desktop_sheet.png`

## 검증 결과 (2026-12-12 — 완료 [되돌리기] 토스트 + `✓ 완료됨` 모아보기)

사은 님이 겪은 문제 그대로: **`Now or Never` 배너나 카드의 ✓를 잘못 누르면 메모가 사라진 것처럼 보이고 되돌릴 방법이 없었다.** 두 가지를 넣었고, **메모 데이터(`state.items`)·꼬리표·목표·Supabase 동기화(`mergeSnapshots`)는 한 줄도 바꾸지 않았다.**

**① 완료 토스트에 `[되돌리기]`**
- `toggleDone(id)`가 `done=true`로 바꾼 뒤 **`✓ 끝냈어요` + `[되돌리기]` 버튼**을 **4.5초** 띄운다(삭제 되돌리기 토스트와 같은 `toastAction()`에 `ms` 인자만 더했다 — 기본값 6000은 그대로).
- 버튼을 누르면 `it.done=false` + `touch()`(upd 갱신) + `saveLocal()` + `render()` + `maybeSync()` → 화면·저장소·기기 간 병합까지 그 자리에서 원복된다. 원복 뒤에는 `✓ 되돌렸어요 — 다시 할 일` 안내가 한 줄로 뜬다.
- **Now or Never 배너의 ✓도 같은 `toggleDone()`을 쓰므로 그대로 되돌릴 수 있고, 되돌리면 배너에 그 메모가 다시 올라온다**(96시간 지난 2건 → ✓ → 1건 → 되돌리기 → 2건).
- 이미 끝낸 메모는 꼬리표에 `#할일`이 없어도 **카드 왼쪽 ✓ 동그라미가 늘 보인다**(`hasHall || hz || isDone`). 그 동그라미의 안내는 `완료 취소 — 다시 할 일로`.

**② 필터 줄 `✓ 완료됨 (N)`**
- 꼬리표 필터 줄에서 **⭐ 중요 칩 바로 옆**에 `✓ 완료됨 N` 칩. 누르면 끝낸 메모만 모아 보고(끄면 전체), **꼬리표·시점·⭐ 필터와 함께** 걸린다.
- 끝낸 보기에서는 흐림을 `0.58 → 0.86`으로 줄이고 취소선은 남겨 읽기 쉽게 했다(`.feed.doneview`).
- 카드 왼쪽 채워진 ✓를 누르면 그 자리에서 되살아나 **목록에서 빠지고 칩 개수가 즉시 줄어든다**. 되살리기는 `다시 할 일로 돌려놨어요` 안내만 띄운다(또 되돌릴 일이 없으므로 버튼 없음).
- 끝낸 메모가 없으면 빈 화면에 **✓ 아이콘 + “끝낸 메모가 아직 없어요. 카드 왼쪽 ✓를 누르면 여기 모여요.”**
- 필터 상태는 저장하지 않는다(새로고침하면 전체로 돌아온다 — 기존 ⭐ 필터와 같다).

**③ 데이터 보존 (직접 확인)**
- 완료 → 되돌리기 → 다시 완료 → 완료 모아보기에서 체크 풀기 → 다시 완료를 모두 돌린 뒤 저장소를 비교: **메모 5개의 id·본문·꼬리표·작성 시각·고정·⭐·시점·사진·삭제 기록·꼬리표 규칙·9단계 목표·1년 실행 항목·이번 주 한 문장 모두 동일**, 달라진 필드는 건드린 메모의 `done`·`upd` 뿐.

**검증**
- 새 `verify_undo_done.py`: **87/87 PASS**(로컬) — 토스트 문구·버튼·pointer-events·손가락 크기(67×31px)·2.6초 생존·4.5초 후 소멸·누르면 원복·`upd` 갱신·버튼 제거, Now or Never 배너 복귀, 완료 칩(개수·aria-pressed·36px)·끝낸 2건만·d1/d2 판별·흐림 0.86·카드에서 되살리기·칩 개수 감소·새로고침 유지·‘할일’ 조합·전체 복귀·빈 화면 안내·0개 표시, 데이터 보존 17항목, 360/390/414/1280/1440 넘침 0(토스트 뜬 상태 포함), 미니앱 동일 동작.
- 회귀: `verify_v10.py` **142/142**, `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_modal.py` **51/51**, `verify_media_keys.py` **96/96**, `verify_sync.py` **33/33**(sw 캐시 `v11` 확인으로 수정), `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**, `verify_star_merge.py` **166/166**, `check_kakao.py` **14/14**.
- `sw.js` 캐시 `memo-inbox-v11`. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update`로 같은 화면.
- 배포 커밋 `72a6123` — `main`·`gh-pages` 동일. 라이브 검증: `verify_undo_done.py` **87/87**, `verify_v10.py` **142/142**, `verify_sync.py` **33/33**, `verify_live.py` **38/38**.
- 스크린샷: `downloads/v11_undo_toast.png` · `v11_done_filter.png` · `v11_done_filter_mobile_toast.png` · `v11_miniapp_done.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_undo_done.py

# 한 구역만: MEMO_SECTIONS=undo,now,filter,preserve,layout,mini
```

## 검증 결과 (2026-12-11 — v10: 성취자 인박스 · 한 문장 · Now or Never · 🎯 목표 · 체크박스)

사은 님이 정리한 v10 스펙 중 여섯 가지를 반영했다(쓰레드 벤치마킹·초안 3건은 별도 작업). **미분류 팝업·미분류 칩은 넣지 않는다**는 결정을 그대로 지켰다.

**① 브랜드 — `성취자 인박스` + 필기체 워드마크**
- 헤더 제목·`<title>`·`apple-mobile-web-app-title`·manifest `name`/`short_name`·미니앱 제목을 모두 **성취자 인박스**로 바꿨다.
- 필기체는 웹폰트를 불러오지 않고 **Nanum Brush Script(OFL)에서 `성취자 인박스` 여섯 글자만 잘라(2.7KB woff) base64로 페이지에 심었다** → 오프라인 미니앱에서도 똑같이 보이고 외부 요청은 0건이다(`@font-face` + `unicode-range`, 이름 `InboxBrush`). 폰트가 없으면 `"Nanum Brush Script" → Gaegu → Pretendard` 순으로 떨어진다.
- 모바일 헤더는 목표 버튼이 아이콘(🎯)만, 600px부터 `🎯 목표` 글자까지. 480px 이하에서는 계정 버튼도 사람 아이콘만이라 **로그인·☁️가 함께 있어도 360~414px에서 필기체 로고가 잘리지 않고 가로 넘침도 0**.

**② 이번 주 꼭 기억할 한 문장**
- 헤더 아래 **42px 얇은 배너**. 누르면 그 자리에서 입력칸으로 바뀌고 `Enter`/바깥 클릭으로 저장, `Esc`는 취소, `✕`는 지우기.
- 메모와 분리된 `state.goals.weekly = {text, at}`. blur 저장은 140ms 늦게 — 바로 닫으면 `✕` 클릭이 사라진 버튼으로 날아가기 때문.

**③ Now or Never — 3일 지난 단기 메모**
- `horizon`이 `tomorrow`·`week`이고 `done`이 아니며 `created`로부터 **72시간** 이상인 메모만. `month`·`five_years`·시점 없음·이미 끝낸 메모는 제외.
- 화면을 가로막지 않는 상단 배너(건수 + 가장 오래된 메모 미리보기 + 시점). 누르면 그 메모가 열리고, ✓를 누르면 바로 완료 체크(다음 메모로 넘어감, 없으면 배너 숨김). 71시간이면 뜨지 않는다.

**④ 🎯 목표 — 9단계 · 최근 1년 실행 항목**
- 헤더 `🎯 목표` 하나 → 전용 시트. ① 1~9단계 목표 입력 ② 실행 항목마다 **상태(시작 전·진행 중·완료)·진행률 슬라이더(0~100%)·상황 메모**.
- 열 때 `goalDraft`로 복사해 편집하고 **저장을 눌러야** 반영된다(닫기만 하면 그대로). 완료를 고르면 진행률 100%.
- 저장은 `state.goals`(`steps`/`stepsAt`, `year[]`/`yearAt`, `updatedAt`) — **메모 배열은 한 글자도 건드리지 않는다.**

**⑤ `[` 한 글자 → 즉시 체크박스 · 카드에서 클릭 토글**
- 본문 입력란(입력창·고치기 시트)에서 줄 첫머리(공백 뒤 포함)에 `[`를 치면 바로 `☐ `로 바뀐다. 줄 가운데 `[`는 그대로. 바뀐 직후 습관처럼 누른 `]`는 삼킨다.
- 카드 본문은 `☐`/`☑` 줄을 **누를 수 있는 체크박스 버튼**으로 그린다(`.chkline`). 누르면 본문의 마커가 바뀌고 `touch()`로 `upd`가 갱신돼 기기 간 병합에 실린다. 접기/펼치기 토글은 넣지 않았다.
- 고치기 시트에는 **체크 항목** 줄이 따로 있어 거기서도 토글되고, 저장을 누르면 메모에 반영된다.
- 기존 본문 표시(`<p class="txt">`)는 체크박스 줄이 없는 메모에서 예전과 똑같다.

**⑥ `1. ` → Enter → `2. `**
- 줄이 `1. 내용`이면 Enter가 저장 대신 다음 번호를 넣는다(Shift+Enter는 그대로 줄바꿈). 번호만 남은 줄에서 Enter를 한 번 더 누르면 번호를 지우고 일반 줄로 빠져나온다(그 다음 Enter가 저장).

**⑦ 미분류 없음**
- 미분류 팝업·미분류 정리 칩을 넣지 않았고, 화면·필터·토스트 어디에도 '미분류'/'분류 없음' 문구가 없다(저장 토스트는 `담았어요` 또는 `담았어요 · #태그`).
- 꼬리표가 안 붙은 메모도 전체 목록에 그대로 보이고 편집·동기화된다(데이터는 손대지 않음).

**⑧ 동기화·데이터 보존**
- 스냅샷(`snapOf`)·병합(`mergeSnapshots`)·비교(`snapDiffers`)에 `goals`를 더했다. **부분별 마지막 수정 우선** — `weekly.at`, `stepsAt`, `yearAt`을 따로 비교해 폰에서 한 문장을, 노트북에서 목표 단계를 고쳐도 둘 다 살아남는다.
- 예전 스냅샷(goals 없음)이 와도 메모·꼬리표는 그대로이고, goals가 없으면 빈 목표로 시작한다. 항목 병합(`id`별 최신 `upd`, 90일 tombstone)은 손대지 않았다.
- 미니앱은 `memo_inbox_goals` 키에 따로 저장(항목별 키 `memo_inbox_item_*`·`memo_inbox_order`·`memo_inbox_rules`는 그대로).

**검증**
- `verify_v10.py`: **142/142 PASS**(로컬) — 브랜드·폰트 로드·헤더 높이, 한 문장(입력·Esc·바깥 클릭·✕·새로고침), 목표(9단계·실행 항목·완료=100%·삭제·닫기 무반영·새로고침 유지·데스크톱 560px 중앙), 체크박스(즉시 변환·`]` 삼킴·가운데 `[` 예외·카드 토글 `upd`·시트 토글·예전 메모 보존), 자동 번호(2·3·빠져나오기·저장·시트), Now or Never(2건 판정·미리보기·열기·✓ 완료·숨김·71시간 제외), 미분류 없음, 기기 두 대 병합(한 문장/9단계/1년 항목/체크박스, 메모 4개 유지), 360·390·414·1280·1440 넘침 0, 로그인 상태 헤더·로고 잘림 없음, 미니앱(외부 요청 0·체크박스·목표·한 문장 유지).
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_modal.py` **51/51**, `verify_media_keys.py` **96/96**, `verify_sync.py` **33/33**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**, `verify_star_merge.py` **166/166**, `check_kakao.py` **14/14**.
- `sw.js` 캐시 `memo-inbox-v10`. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update`로 같은 화면.
- 스크린샷: `downloads/v10_mobile.png` · `v10_mobile_360.png` · `v10_mobile_dark.png` · `v10_mobile_dark_goals.png` · `v10_mobile_top.png` · `v10_mobile_now.png` · `v10_mobile_checks.png` · `v10_mobile_goals_empty.png` · `v10_mobile_goals_filled.png` · `v10_mobile_loggedin.png` · `v10_mobile_414.png` · `v10_macbook.png` · `v10_desktop.png` · `v10_desktop_full.png` · `v10_desktop_goals.png` · `v10_miniapp.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \\
  python3 projects/memo-inbox/verify_v10.py

# 한 구역만: MEMO_SECTIONS=brand,week,goals,check,number,now,noclass,sync,layout,mini
```

## 검증 결과 (2026-12-11 — ⭐ 중요 표시 + 저장할 때 "이어서 합칠까요?" + 모바일 스크롤 잠금·확대 금지 + 카드 스와이프)

사은 님 요청 다섯 가지를 한 번에 반영: **① 중요한 메모에 ⭐ ② 같은 꼬리표 메모가 있으면 저장할 때 합칠지 묻기 ③ 모바일에서 시트 뒤 배경이 따라 움직이는 문제 + 앱 안 확대 막기 ④ 카드를 왼쪽으로 밀면 삭제·오른쪽으로 밀면 ⭐**.

**① ⭐ 중요 표시**
- 메모 객체에 **optional 필드 `star:true`** 만 더한다. 예전 메모는 이 필드가 없고 그대로 동작한다(`starOf()`가 `star === true`만 참으로 봄). 별을 끄면 필드를 지워 저장 데이터에 잔재를 남기지 않는다.
- 카드 오른쪽 아래(시간 옆)에 **30×30px 별 버튼**. `margin:-4px -5px -4px 0`으로 레이아웃 차지 폭은 20px이라 켜고 꺼도 카드·본문 폭이 바뀌지 않는다(실측 354/256px 그대로). 켜면 금색(`--star:#F5A524`, 다크 `#FFC24B`)으로 채워지고 카드에 따뜻한 테두리·배경이 생긴다. 누르면 `touch()`로 `upd`가 갱신돼 기기 간 병합에 그대로 실린다.
- 입력창 `언제` 줄 끝 **중요** 칩(`#draftStar`), 고치기 시트 **중요 표시** 버튼(`#editStar`)에서도 토글. 입력창 쪽은 저장 후 자동으로 꺼져 다음 메모에 실수로 따라붙지 않는다.
- 필터 줄 `전체` 옆에 **⭐ 중요 N** 칩 — 누르면 별 표시한 메모만. 꼬리표 필터·시점 필터와 **함께** 걸리고, 셋 다 켜서 결과가 없으면 “⭐ 표시한 메모가 아직 없어요…” 안내가 뜬다.

**② 저장할 때만 "이어서 합칠까요?"**
- 타이핑 중(`input` 이벤트)에는 아무 창·토스트도 띄우지 않는다. 확인은 **저장 버튼·Enter가 부르는 `submitMemo()`에서만** 한다.
- 합칠 대상: 아직 **완료하지 않은** 메모 중 새 메모와 **꼬리표가 겹치고** 아래 중 하나를 만족하는 가장 비슷한 메모 1개.
  1) 겹친 꼬리표가 **직접 만든 꼬리표**(기본 7종이 아님 — 예: `#피클한테시킬것`, `#운동루틴`) → 그 꼬리표 자체가 '모음'이라 내용이 달라도 묻는다.
  2) 본문 낱말이 **2개 이상** 겹칠 때, 3) 짧은 메모에서 **절반 이상** 겹칠 때.
  기본 7종(할일·쇼핑·생활 등)은 넓은 분류라, 내용이 전혀 다르면 묻지 않는다(예: “지그재그에서 니트 주문하기” vs “쿠팡에서 세제 사기”). 이 기준을 넓히면 저장할 때마다 창이 떠서 오히려 방해가 되므로 이렇게 잡았다.
- 시트에는 **기존 메모(시간·📌·⭐·본문 미리보기·꼬리표)**와 **지금 쓴 내용**을 나란히 보여 주고, `이 메모에 합치기` / `새 메모로 저장` 두 버튼만 둔다.
- 합치면 본문을 `\n`으로 이어 붙이고, 새 메모의 꼬리표를 합집합으로 더하고, 사진은 **4장 한도**까지 합치며(넘치면 몇 장을 못 담았는지 토스트로 알림), ⭐는 둘 중 하나라도 있으면 유지, 시점은 기존에 없을 때만 새 것으로 채운다. `touch()`로 `upd` 갱신 → `mergeSnapshots`가 최신으로 병합.
- 시트를 닫거나 `Esc`를 누르면 **입력한 내용·붙인 사진이 그대로 남아** 고쳐 쓸 수 있다(확인만 취소).
- 합친 메모는 제자리(원래 날짜 그룹)에 남고 `fresh` 테두리로 잠깐 강조된다.

**③ 모바일 — 배경 스크롤 잠금**
- `openSheet`·`openAuth`·`openLightbox`가 `syncPageScrollLock()`을 부른다. 열릴 때 `window.scrollY`를 저장하고 `body{position:fixed; top:-Ypx; left/right:0; width:100%; overflow:hidden}` + `html{overflow:hidden}`, 닫을 때 원래대로 되돌리고 `window.scrollTo(0, Y)`로 복원한다(iOS 사파리는 `overflow:hidden`만으로는 고무줄처럼 밀린다).
- `.sheet`·`.copybox`·`.modal`에 `overscroll-behavior:contain`, `.scrim`에 `overscroll-behavior:none; touch-action:none` + `touchmove` `preventDefault`(배경에서 시작한 손짓만 차단, 시트 안 스크롤은 그대로).

**④ 모바일 — 확대 금지**
- `<meta name=viewport>` → `width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover`.
- `html`·`body` `touch-action:pan-x pan-y`(두 번 탭 확대·핀치 차단, 스크롤은 유지), `button`·`a` `touch-action:manipulation`.
- `gesturestart/gesturechange/gestureend` `preventDefault`, `touchstart`/`touchmove`에서 손가락 2개 이상이면 `preventDefault`.
- 좁은 화면(≤719px)에서 `input, textarea, select`를 **16px 이상**으로 고정(iOS가 작은 입력칸을 누를 때 화면을 확대하는 문제 방지).

**⑤ 카드 스와이프 — ← 삭제 · → ⭐**
- 카드(`.item`)마다 앞뒤에 액션 막(`.swact.star` · `.swact.del`)을 깔고, 카드를 `translateX`로 밀어 드러낸다. 액션 막은 평소 `opacity:0`·`pointer-events:none`.
- `touch-action:pan-y`로 세로 스크롤은 브라우저에 남기고 가로만 JS가 받는다. `pointerdown` → `pointermove`에서 `|dx| > 14` 이고 `|dx| > |dy| × 1.4`일 때만 스와이프로 진입하고, 세로로 먼저 움직이면 상태를 버리고 그냥 스크롤한다.
- 오른쪽 70px 이상 → `toggleStar()`(⭐ 켜기/끄기, `upd` 갱신 → 동기화). 왼쪽 90px 이상 → `deleteItem(id, true)`(tombstone + **6초 되돌리기 토스트**, 되돌리면 tombstone을 지우고 `upd`를 새로 찍어 다른 기기에서도 살아남는다).
- 손을 뗀 뒤 `click`을 한 번(400ms) 무시해 고치기 시트가 실수로 열리지 않는다. 시트·로그인·사진 보기가 열려 있으면 스와이프 금지. 마우스(pointerType)는 무시해 데스크톱은 기존 버튼·⋯ 그대로.
- ⚠ 처음엔 스와이프 이동이 화면에 먹지 않았다 — `.item`의 `animation:pop … both`가 마지막 keyframe의 `transform:none`을 계속 적용하고 있었다. fill-mode를 빼고 드래그 중에는 `animation:none`으로 바꿔 실제로 카드가 따라 움직이게 고쳤다(`getComputedStyle().transform`으로 검증).

**검증**
- `verify_star_merge.py`: **166/166 PASS**(로컬) — 예전 메모 3개 보존, 별 토글·저장소 `star`·`upd`·카드 폭 불변(354/256px)·터치 30px, ⭐ 필터/꼬리표·시점과 조합, 빈 상태 문구, 입력창·시트 별, 새로고침 유지, 병합 시트 문구·미리보기·입력 유지·배경 고정·중앙 카드(560px)·`새 메모로 저장`·`합치기`(본문 두 줄·⭐ 유지·`upd` 갱신·사진 4장), 적는 중 무반응, Esc 닫기, 완료 메모 제외, 스와이프(오른쪽 100px ⭐ / 왼쪽 115px 삭제 / 55·50px 무동작 / 세로 무간섭 / 시트 열림 중 무동작 / 마우스 드래그 무동작 / 되돌리기), 기기 두 대에서 별·합친 본문 병합(1개 유지), 미니앱 동일 동작, 모바일·데스크톱 390/1440 가로 넘침 0, 콘솔 오류 0.
- 배경 스크롤: 320px 스크롤 후 시트를 열면 `body{position:fixed; top:-320px}` 유지, 닫으면 320px 복귀, 꼬리표 관리·로그인 모달도 동일.
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_modal.py` **51/51**, `verify_media_keys.py` **96/96**, `verify_sync.py` **33/33**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**, `verify_live.py` **38/38**(라이브).
- `sw.js` 캐시 `memo-inbox-v9`. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update`로 같은 화면.
- 스크린샷: `downloads/memo_star_mobile.png` · `downloads/memo_star_mobile_all.png` · `downloads/memo_star_desktop.png` · `downloads/memo_merge_mobile.png` · `downloads/memo_merge_desktop.png` · `downloads/memo_star_miniapp.png` · `downloads/memo_swipe_mobile.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_star_merge.py
```

## 검증 결과 (2026-12-09 — 메모칸 확대 + 시점 탭 바 분리)

사은 님이 맥북에서 직접 써 보고 두 가지를 요청: **① 메모칸이 너무 작다(카톡처럼 시원하게·창 늘이고 줄이기)** **② 왼쪽에서 꼬리표와 시점이 색까지 비슷해 헷갈린다**.

**① 메모칸 (720px 이상 = 데스크톱·맥릶)**
- `.composer textarea`: `min-height:150px` · `max-height:45vh` · **`resize:vertical`**. 모바일은 기존 그대로(`min-height:30px`, 자동 확장 180px, `resize:none`).
- 자동 확장(`autoGrow`)을 다시 썼다. 이제 **손으로 끈 높이(`data-mh`)를 기억**하고, 글을 써도 그 아래로 줄어들지 않는다(내용이 더 길면 45vh까지 늘어남). 크기는 CSS의 `min/max-height`를 그대로 읽어 모바일·데스크톱·모달이 같은 함수로 동작한다.
- 모달(`.sheet`): 가로 **`min(560px,92vw)`**, 최대 높이 **`min(88vh,820px)`**, 본문 `textarea` **`min-height:200px`** · `max-height:45vh` · `resize:vertical` · `flex:none`(flex 카드가 높이를 도로 줄이지 않게). 실측 1440×900에서 `560×769`, 본문 200px → 끌면 325px까지 유지.
- 모바일(390×844)은 기존 바텀시트·본문 86px 그대로, 가로 넘침 0.

**② 시점 ↔ 꼬리표 분리**
- 위치: `#hfilter`를 왼쪽 `.side`에서 빼서 **메모 목록 바로 위**(`section.feedcol` → 시점 탭 바 → `#feed`)로 옮겼다. 데스크톱은 오른쪽 목록 첫 줄(`hf=(576,68)` / `side`는 `158~550`), 모바일은 꼬리표 아래·목록 바로 위(간격 14px). 2단 그리드에서 사이드바가 두 행에 걸쳐 있으면 목록이 짧을 때 시점 바와 목록 사이가 벌어지므로, 탭 바와 목록을 한 칸(`.feedcol`)에 묶었다.
- 시각: 무지개 색 점을 없애고 **회색 트랙 위의 세그먼트 탭**(`전체`·내일·일주일·한 달·5년 뒤 + 개수)으로. 선택은 강조색(`--accent`) 하나만, 나머지는 중립 톤. `전체` 탭을 새로 넣어 한 번에 풀 수 있게 했다. 카드의 시점 배지도 **작은 시계 + 차분한 단색**, 입력창 안 `언제` 칩도 선택 시 강조색 하나로 통일(주황·파랑·보라·초록 제거).
- 기존 데이터·저장·동기화·사진·단축키 로직은 그대로다(메모 객체에 필드 추가 없음, `memo_inbox_v1` 구조 무변).

**검증**
- `verify_media_keys.py` **96/96 PASS**(로컬·라이브) — 1440·1280에서 입력칸 150px·45vh·`resize:vertical`, 시점 탭 바가 사이드바 밖·목록 위 12px, 꼬리표→통계 16px, 모바일은 콤팩트 유지, 기존 사진·단축키 전수.
- `verify_modal.py` **51/51 PASS**(로컬·라이브) — 560px·88vh/820px 중앙 카드, 본문 200px·45vh·resize, 719↔720 경계, 모바일 바텀시트.
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_sync.py` **33/33**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **9/9**, `check_kakao.py` **14/14**, `verify_live.py` **38/38**(라이브).
- 실제 마우스로 모서리를 끌어 확인: 입력창 150→310px 유지(글 써도 310), 모달 200→325px 유지, 빈 값이면 다시 150px, 30줄을 넣으면 405px(45vh)에서 멈춤.
- `sw.js` 캐시 `memo-inbox-v8`. 미니앱(`61ce26a0-434a-49ce-a7dd-c1be1de3004f`)도 `build_miniapp.py` → `mini-app update`로 같은 화면.
- 스크린샷: `downloads/memo_v7_desktop.png`(1440×900) · `downloads/memo_v7_modal.png` · `downloads/memo_v7_mobile.png`(390×844) · `downloads/memo_v7_macbook.png`(1280×800) · `downloads/memo_v7_desktop_dark.png` · `downloads/memo_v7_modal_resized.png`

## 검증 결과 (2026-12-09 — 사이드바 여백 + 사진 붙여넣기 + 키보드 단축키)

**왼쪽 사이드바 여백**
- 원인: `.hintrow` 아래 여백(`padding-top:7px`)이 곧바로 `#hfilter`(시점 줄)에 붙고, `.side` gap 10px에 통계 `margin-top:4px`만 더해져 입력창→힌트→시점→꼬리표→통계가 서로 붙어 보였다.
- 수정: `.side` gap **16px**, `.hintrow` 위 **12px**, `#hfilter` 위 **14px**, `#filters` 위 **12px**, `.filters` `row-gap 8px`, 통계 카드 위 **16px**(gap으로). 실측(1440·1280): 입력창→힌트 `12.4` · 힌트→시점 `14.4` · 시점→꼬리표 `12` · 꼬리표→통계 `16`, 칩 줄 사이 `8`, 겹침 0. 390×844도 같은 값에 가로 넘침 0.
- 입력창의 `언제 볼까` 줄은 사진 버튼이 들어오면서 폭이 좁아져 `언제` + 단축키 힌트가 한 줄에 들어가게 다듬었다(모바일은 힌트 숨김).

**사진 붙여넣기**
- 메모 객체에 **optional 필드 `images:[dataURL]`** 만 더한다. 예전 메모는 이 필드가 없고 그대로 동작하며, 저장·동기화 구조(`memo_inbox_v1`·`pushRemote`·`pullRemote`·`mergeSnapshots`·`snapDiffers`)는 손대지 않았다(`touch()`로 `upd`가 갱신돼 항목 단위 병합에 그대로 실린다).
- 붙인 사진은 `<canvas>`로 긴 변 **1000px**, 품질 **0.78**(WebP 우선, 안 되면 JPEG)로 줄이고, data URL이 **15만 자**를 넘으면 더 줄여 맞춘다. 메모당 **4장**까지.
- 입력창: `Ctrl/⌘+V` 붙여넣기(paste의 `clipboardData.items`에서 `image/*`) · `🖼` 버튼(파일 선택) · 드래그앤드롭. 붙이면 입력창 안에 64px 썸네일과 `×` 빼기가 뜨고, **글자 없이 사진만으로도 Enter 저장**된다.
- 카드: 76px 썸네일(한 장이면 190px 큰 미리보기), 누르면 라이트박스 확대·`‹ ›`·`Esc`/바깥 클릭 닫기. 고치기 시트에서 사진 추가·삭제·붙여넣기 모두 되고, 사진만 남기고 저장하는 것도 허용.
- 저장 공간 보호를 위해 장당 상한을 두고, `#imgFile` 선택 대상은 시트가 닫히면 입력창으로 되돌린다.

**키보드 단축키**
- 시점: **⌥(Option)/Alt+1~4**, **⌥0** 해제. 맥에서 Option+숫자는 `e.key`가 `¡™£¢`로 바뀌므로 **`e.code`(Digit1~4·Digit0)** 로 판별하고 `preventDefault()`로 글자가 찍히지 않게 한다. **Ctrl+1~4·0**도 같이 동작한다(⌥↔⌃ 서로 통함).
- 고치기 시트: **⌘/Ctrl+Enter** 저장, **⌥/Ctrl/⌘+P** 고정. 입력칸 밖에 포커스가 있으면 숫자 `1~4·0` 만 눌러도 시점이 바뀐다.
- `Esc`: 고치기 본문에 커서가 있으면 한 번은 커서만 빼고(`Esc → 1 → ⌘↵` 로 이어 쓰게), 한 번 더 누르면 닫힌다.
- 헤더 **⌨**(720px 이상에서만 노출) → **단축키 안내·바꾸기** 모달(460px 중앙 카드, 모바일에선 숨김). 7개 항목(내일·일주일·한 달·5년 뒤·시점 해제·고정·바로 저장)마다 현재 키 뱃지와 `변경` 버튼, `기본값으로 되돌리기`. `변경` 뒤 원하는 조합을 누르면 저장되고 시점 칩 힌트·저장 버튼 힌트가 바로 갱신된다.
- 설정은 **`memo_inbox_shortcuts_v1`** 에만 저장한다(메모 데이터·동기화와 완전 분리). 수식 키 없는 단일 문자·숫자는 입력창에 글자가 찍히므로 거부하고 안내를 띄운다.
- 힌트는 `⌥1`~`⌥4`·`⌘↵`처럼 아주 작게(`.keytip`) 붙고, 720px 미만·터치 화면에서는 숨긴다.

**검증**
- `verify_media_keys.py`: **85/85 PASS**(로컬·라이브 동일) — 여백 5종 × 3해상도, 예전 메모 보존, 붙여넣기→썸네일→사진만 저장→새로고침 유지, data URL·용량 예산, 확대 보기·다음 사진, 고치기에서 파일 선택·붙여넣기·빼기·⌘↵/Ctrl+↵ 저장, 드래그앤드롭, 4장 제한, ⌥1~4·0·Ctrl+3에서 글자 안 찍힘, 모달 ⌥2·⌥P·Esc 두 번, 입력칸 밖 숫자, 단축키 변경→새로고침 유지→새 키 동작→예전 키 무효→기본값 복원, 모바일 힌트 숨김·사진 저장, 콘솔 오류 0.
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_horizon.py` **45/45**, `verify_modal.py` **48/48**, `verify_sync.py` **33/33**, `verify_miniapp.py` **25/25**, `verify_miniapp_horizon.py` **8/8**, `check_kakao.py` **14/14**, `verify_live.py` **38/38**.
- `sw.js` 캐시 `memo-inbox-v7`. 배포 커밋 `5a5e5ee`(본체) · `1369aec`(시트 열림 중 토스트 위치 수정), `main`·`gh-pages` 동일.
- 스크린샷: `downloads/memo_img_desktop.png`(1280×800, 사진 4장 카드) · `downloads/memo_img_mobile.png`(390×844) · `downloads/memo_img_lightbox.png` · `downloads/memo_shortcuts_modal.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_media_keys.py

# 라이브 배포본
MEMO_BASE="https://achiever2520.github.io/memo-inbox/" \
  python3 projects/memo-inbox/verify_media_keys.py
```

## 검증 결과 (2026-12-09 — 넓은 화면 중앙 모달)

- 데스크톱·맥북(넓은 화면)에서 하단에 가로로 길게 뜨던 바텀시트를 **화면 정중앙의 세로 직사각형 모달 카드**로 바꿨다. `@media (min-width:720px)`에서만 적용되고, 모바일은 기존 바텀시트 그대로다.
  - `.sheet`를 `left:50%·top:50%`에 두고 `width:min(460px,92vw)`, `max-height:min(82vh,720px)`, `border-radius:22px`, `padding:22px 24px 24px`, `box-shadow:0 24px 60px rgba(0,0,0,.22)`로 중앙 정렬.
  - 열림/닫힘은 `translate(-50%,-50%) scale(.96) translateY(8px)` → `scale(1) translateY(0)` + opacity로. 바텀시트용 그랩 핸들은 넓은 화면에서 숨긴다.
  - 내용이 카드보다 길면(꼬리표 관리·도움말) 카드 안에서 스크롤되고, **닫기 버튼은 카드 아래에 붙어** 있다가 같이 움직이지 않는다(`position:sticky`).
  - 닫힌 시트는 `visibility:hidden;pointer-events:none`으로 화면 가운데 클릭을 가로채지 않는다(모바일은 화면 아래로 완전히 내려가 있어 그대로).
  - 로그인 모달도 같은 720px 경계로 맞춰(기존 760px) 넓은 화면에서 중앙 정렬.
- `verify_modal.py`: **47/47 PASS** — 1440×900에서 편집 시트 `460×545`, 꼬리표 관리·도움말 `460×720`(내용 876px은 카드 안에서 스크롤, 닫기 버튼은 보임), 모두 `cx=720/720·cy=450/450`로 정확히 중앙. 복사 시트(클립보드 막힌 화면)도 중앙. 719px는 하단 밀착·전폭·위쪽 모서리 24px, 720px부터 460px 중앙 카드. 모바일 390×844는 하단 밀착·그랩 보임 그대로. Esc 닫힘, 닫힌 시트가 가운데 클릭을 가로채지 않음, 로그인 모달 중앙(420px), 콘솔 오류 0.
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_sync.py` **33/33**, `verify_miniapp.py` **25/25**, `check_kakao.py` **14/14**. `sw.js` 캐시 `memo-inbox-v5`.
- 스크린샷: `downloads/memo_desktop_modal_edit.png`, `downloads/memo_desktop_modal_tags.png`, `downloads/memo_mobile_modal_edit.png`, `downloads/memo_mobile_modal_tags.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_modal.py

# 라이브 버전
MEMO_BASE="https://achiever2520.github.io/memo-inbox/" \
  python3 projects/memo-inbox/verify_modal.py
```

## 검증 결과 (2026-12-09 — 모바일 가로 밀림 수정 + 시점)

**모바일 가로 밀림(아이폰) 원인과 수정**
- 아이폰에서 화면을 옆으로 밀면 헤더·입력창·카드가 잘리고 오른쪽에 검은 여백이 생기던 문제. 원인은 ① 헤더 줄이 폰 폭보다 넓어질 수 있던 것(계정 버튼이 `flex:0 0 auto` + 이름 길이에 따라 최대 160px) ② `.composer textarea`가 `min-width:auto`라 flex 최소 폭이 브라우저마다 달라 넓어질 수 있던 것 ③ `body`의 `overflow-x:hidden`이 아이폰 사파리에서 페이지 이동을 막지 못하는 것.
- 수정: `html`·`body`에 `overflow-x:clip`(+`hidden` 폴백)·`max-width:100%`·`overscroll-behavior-x:none`, 헤더 `brand`/계정 버튼 ellipsis + `flex:0 1 auto`, `textarea` `min-width:0;width:100%`, 긴 URL·긴 글 `overflow-wrap:anywhere;word-break:break-word`, 시트·토스트·모달 `max-width:100%`, 가로 스크롤 영역(필터 줄)은 `overscroll-behavior-x:contain`으로 안에서만 스크롤, 그리고 창이 옆으로 밀리면 제자리로 돌리는 안전장치. 폭 400px 이하에서 헤더 여백·폰트·버튼 크기 축소.

**시점(언제 볼 메모인지)**
- 메모 항목에 선택 필드 `horizon`(`tomorrow`·`week`·`month`·`five_years`)와 `horizonSetAt`만 더한다. **예전 메모는 이 필드가 없고 그대로 동작**한다(시점 없음).
- 입력 카드 안 `언제 볼까` 칩 4개로 한 번 탭 선택/해제. 카드 배지를 누르면 순환(내일→일주일→한 달→5년 뒤→해제), 편집 시트에서도 선택/해제. 카드의 완료 동그라미는 `#할일`이거나 시점을 고른 메모에 나온다(최근에 끝낼 것들을 바로 끝내라고).
- 필터 줄 위 `시점` 줄에 개수 배지가 붙고 꼬리표 필터와 함께 걸러진다. 다시 누르면 해제(전체).
- 동기화는 항목 단위 병합(`upd` 최신 우선) 그대로라 `horizon` 변경도 `touch()`로 `upd`가 갱신되어 다른 기기로 넘어간다. `mergeSnapshots`·`snapDiffers`·`pushRemote`·`pullRemote` 로직은 손대지 않았다.
- `sw.js` 캐시 `memo-inbox-v6`.
- `verify_horizon.py`: **45/45 PASS** — 모바일 390×844·데스크톱 1440×900에서 빈 화면·시트·필터 끝까지 스크롤·긴 URL·긴 글 상태 모두 `scrollWidth == innerWidth`(넘침 0), 예전 메모 3개 보존, 시점 선택→저장→힌트/토스트/배지, 시점 필터, 배지 순환, 편집 시트 저장, 새로고침 유지, 기기 두 대에서 시점 병합·메모 손실 없음, 콘솔 오류 0.
- 미니앱 판본도 같은 시점 UI: `verify_miniapp_horizon.py` **8/8 PASS**(항목별 저장 키에 `horizon` 보존, 시점 필터, 새로고침 유지, 넘침 0).
- 회귀: `verify.py` **28/28**, `verify_tags.py` **40/40**, `verify_modal.py` **47/47**, `verify_sync.py` **33/33**.
- 스크린샷: `downloads/memo_horizon_mobile.png`, `memo_horizon_dark.png`, `memo_horizon_filter_mobile.png`, `memo_horizon_desktop.png`, `memo_horizon_dark_sheet.png`, `memo_horizon_miniapp.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_horizon.py
```

## 검증 결과 (2026-12-09 — 꼬리표 추가·수정·삭제)

- `CATS`를 **기본값(DEFAULT_CATS)** 으로 두고, 실행 중 꼬리표 목록은 `state.rules`(이름·색·자동 분류 낱말 `{낱말:가중치}`·`todo` 플래그)로 관리한다. 첫 실행·기존 사용자는 기본 7종이 그대로 초기값(`rulesUpdatedAt: 0`).
- 꼬리표 관리 화면: 필터 줄 끝 `🏷️ 꼬리표 관리` 또는 도움말 시트의 같은 버튼 → 추가(이름+낱말 쉼표 구분)·수정(이름/낱말, 기본 7종 포함)·삭제(두 번 눌러 확인)·기본값 복원. 낱말은 사용자가 넣은 것만 가중치 3, 기존 낱말은 원래 가중치 유지.
- 이름을 바꾸면 그 꼬리표가 달린 메모도 함께 바뀌고(메모는 삭제하지 않음), 삭제하면 메모에 붙은 꼬리표는 남아 필터에 dashed 커스텀 칩으로 계속 보인다. `할일`은 `todo` 플래그로 따라가서 이름을 바꿔도 완료 체크 동그라미가 유지된다.
- 동기화: `snapshot()`·`mergeSnapshots()`·`pushRemote()`·`pullRemote()`에 `rules`·`rulesUpdatedAt` 포함. `rules`가 없는 예전 스냅샷이 와도 안전(로컬 규칙 유지 + 서버로 업로드). `sw.js` 캐시 `memo-inbox-v4`.
- `verify_tags.py`: **40/40 PASS**(로컬·라이브 동일) — 추가→`오늘 필라테스 예약`이 `#운동`으로 자동 분류, 이름 변경이 필터 칩·기존 메모 칩에 반영(필터를 건 채 바꿔도 목록·필터가 따라감), 기본 꼬리표 낱말 수정 반영, 삭제 후 메모 3개 그대로, 기본값 복원, 새로고침 유지, 모바일 390·데스크톱 1280 넘침 없음, 콘솔 오류 0.
- `verify_sync.py`: **33/33 PASS** — 꼬리표 추가가 서버로 올라가 다른 기기에 내려오고, 다른 기기에서 바꾼 이름이 되돌아오며, rules 없는 예전 스냅샷에서도 로컬 꼬리표가 살아남고 업로드됨.
- 회귀: `verify.py` **28/28**, `verify_miniapp.py` **25/25**, `check_kakao.py` **14/14**, `verify_live.py` **38/38**(라이브), `verify_sync.py` 라이브 **33/33**.
- 미니앱(`mini-apps/memo-inbox`)도 같은 꼬리표 관리 화면을 쓰고, 설정은 `memo_inbox_rules` 키에 이 기기 저장(동기화 없음).
- 스크린샷: `downloads/memo_tags_mobile_sheet.png`, `downloads/memo_tags_desktop_sheet.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_tags.py
```

## 검증 결과 (2026-12-08 — 기기 간 동기화 수정)

- 원인: ① `pushRemote()`가 `updateUser`를 먼저 호출하고 실패하면 테이블 upsert까지 건너뜀 ② `pullRemote()`가 `getSession()`의 **토큰 캐시(user_metadata)** 만 읽어서 다른 기기에서 추가한 메모가 영원히 안 보임.
- 수정: 테이블 upsert를 먼저·독립 실행 + 메타데이터는 보조 백업, 읽을 때는 `auth.getUser()`로 서버 최신값을 받아 3중 병합(로컬·테이블·메타데이터). ☁️ 클릭 = 수동 pull+push. `sw.js` 캐시 `memo-inbox-v3`.
- `verify_sync.py`: **25/25 PASS**(로컬 · 라이브 동일) — 기기 A(폰)에 2개 → 기기 B(노트북)에서 그대로 내려옴, B에서 추가 → A에서 ☁️ 클릭해 내려옴, B에서 삭제 → A에서도 사라지고 되살아나지 않음, 기기에만 있던 메모 1개가 지워지지 않고 서버에 합쳐져 3개, 자동 재확인에서 불필요한 재업로드 없음, 테이블 42501 오류 상황에서도 계정 데이터로 저장·`☁️ 동기화됨`, 메모 0개·로그인만 해도 ☁️ 노출, 콘솔 오류 0.
- `verify.py` **28/28**, `check_kakao.py` **14/14**, `verify_miniapp.py` **20/20** 회귀 통과.
- 스크린샷: `downloads/memo_inbox_sync_desktop.png`, `downloads/memo_inbox_sync_mobile.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_sync.py

# 라이브 버전에 대해서도 같은 검증
LD_LIBRARY_PATH=... MEMO_BASE="https://achiever2520.github.io/memo-inbox/" \
  python3 projects/memo-inbox/verify_sync.py
```

## 검증 결과 (2026-12-03)

- `verify.py`: **28/28 PASS** — 모바일 390×844, 데스크톱 1280×800에서 입력·자동 태그·필터·검색·완료·고정·태그 수정·삭제·새로고침 유지, 가로 넘침 없음, 콘솔 오류 없음, Supabase SDK 로드 확인.
- `check_kakao.py`: **14/14 PASS**(로컬) — 카카오 버튼 노출·문구·배경 `rgb(254,229,0)`·`또는 이메일로` 구분선·최상단 배치(버튼<탭<이메일)·모달이 화면 안에 들어옴·클릭 시 `accounts.kakao.com` 로그인 화면으로 이동, 콘솔 에러 0.
- 미니앱 `projects/memo-inbox/verify_miniapp.py`: **20/20 PASS** — 외부 요청 0건, 항목별 저장 키, 삭제 시 키 제거, 새로고침 유지.
- 미리보기: `downloads/memo_inbox_preview.png` (폰 + 노트북 한 장)
- 배포 후 라이브 검증 `projects/memo-inbox/verify_live.py`: **38/38 PASS** — 라이브 URL HTTP 200, 모바일 390×844·데스크톱 1280×800에서 콘솔 에러 0·실패 요청 0, 입력→자동 태그 7/7→필터→검색→로그인 모달 오픈, **카카오 버튼 노출·색·구분선·최상단 배치**, 새로고침 유지, 서비스 워커 등록. 스크린샷 `downloads/memo_inbox_live.png`

```bash
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify_live.py
```

```bash
# 검증 실행 (Playwright 필요)
LD_LIBRARY_PATH=/workspace/libs/root/usr/lib/x86_64-linux-gnu:/workspace/libs/root/lib/x86_64-linux-gnu \
  python3 projects/memo-inbox/verify.py
```

## 자동 분류 규칙 손보기

앱에서 **🏷️ 꼬리표 관리**로 꼬리표·낱말을 고치는 게 기본이고, 그 초기값(기본 7종)을 바꾸려면 `index.html`의 `DEFAULT_CATS` 배열을 고친다. 각 분류의 `kw`는 `{ "낱말": 가중치 }`이고, 점수가 가장 높은 분류가 1순위, 2순위는 점수가 2 이상이면서 1순위와 2점 이내일 때 붙는다. 점수를 고친 뒤 `python3 projects/memo-inbox/build_miniapp.py`로 미니앱에 반영한다.
