# 메모 인박스 — 생각나는 대로 던지는 곳

카톡 '나에게 보내기'처럼 아무 생각이나 한 줄 던지면, **한국어 규칙으로 꼬리표를 자동으로 붙여** 날짜별 타임라인에 쌓아 주는 초고속 메모 인박스.
폰(사파리 홈 화면 추가)과 노트북(브라우저)에서 같은 계정으로 이어지고, 로그인 없이도 이 기기에는 그대로 저장된다.

- **웹(PWA)**: `projects/memo-inbox/` (이 폴더)
- **피클 미니앱**: `mini-apps/memo-inbox/index.html` — 이 폴더의 `index.html`에서 `build_miniapp.py`로 생성 (외부 CDN·Supabase 없이 기기 저장소만 사용)

## 기능

| 영역 | 내용 |
| --- | --- |
| 입력 | 화면을 열면 입력창에 바로 커서. `Enter` 저장, `Shift+Enter` 줄바꿈. 입력하는 동안 **어떤 꼬리표로 담길지 미리 보여 줌** |
| 자동 분류 | 태그를 안 써도 낱말·문맥으로 1~2개 자동 부착. 직접 `#태그`를 쓰면 그 태그로 등록(7개 분류에 맞는 말은 자동 정규화, 예: `#쇼핑` → `#쇼핑·생활`) |
| 분류 7종 | `#할일` `#콘텐츠소재` `#깨달음` `#아이디어` `#사업·B2B` `#쇼핑·생활` `#감정·일기` + 직접 만든 커스텀 태그가 필터 탭에 자동 추가 |
| 목록 | 오늘/어제/날짜별 타임라인, 📌 고정 그룹, 완료한 `#할일`은 흐리게 취소선 |
| 조작 | `⋯` 시트에서 내용 수정 · 꼬리표 추가/해제 · 고정 · 복사 · 삭제(두 번 눌러 확인), `#할일`은 카드 왼쪽 동그라미로 완료 체크 |
| 검색 | 헤더 🔍 또는 `/` 키. 본문·꼬리표 동시 검색 |
| 동기화 | Supabase 로그인 — **카카오로 1초 시작**(`#FEE500`, OAuth) 또는 이메일 로그인. 기기 간 항목 단위 병합(삭제 기록 포함), 창을 다시 보면 자동으로 최신화 |
| 설치 | `manifest.json` + 서비스 워커 → 아이폰·안드로이드 홈 화면, PC 크롬 앱 설치 |
| 테마 | 라이트/다크 자동, 390px 폰 1단 · 1024px 이상 2단(입력+필터 / 타임라인) 반응형 |

## 파일

| 파일 | 역할 |
| --- | --- |
| `index.html` | 앱 전체(HTML·CSS·JS 인라인). 자동 분류 엔진 포함 |
| `manifest.json` | PWA 설치 정보 |
| `sw.js` | 서비스 워커(앱 껍데기 캐시, 화면은 네트워크 우선) |
| `icon.svg`, `icon-192.png`, `icon-512.png`, `icon-maskable-512.png`, `apple-touch-icon-180.png`, `favicon-32.png` | 아이콘 |
| `make_icons.py` | 아이콘 재생성(PIL) |
| `verify.py` | 모바일 390×844 · 데스크톱 1280×800 자동 검증(입력→자동 태그→필터→검색→완료→고정→수정→삭제→새로고침) |
| `make_preview.py` | `downloads/memo_inbox_preview.png` 미리보기 생성 |
| `build_miniapp.py` | 이 페이지에서 피클 미니앱 버전을 생성 |

## 계정·저장 (Supabase)

- 프로젝트: `https://bdppkxapsetbbjjpqmah.supabase.co` (훅팟과 같은 프로젝트, publishable key는 `index.html`의 `SB_KEY`)
- `@supabase/supabase-js@2`(jsDelivr) 로드 후 이메일+비밀번호 로그인/회원가입. CDN·오프라인이면 **게스트 모드**로 그대로 동작(localStorage).
- **이중 저장**
  1. `auth.updateUser({ data: { memo_inbox_items } })` — 계정 메타데이터. 테이블이 없어도 항상 동작.
  2. `public.memo_inbox` 테이블 upsert — 있으면 2차 백업, 없으면(PGRST205) 조용히 건너뜀.
- 로그인 시 테이블 → 메타데이터 순으로 읽어 **항목 단위로 병합**(`id`별 최신 `upd`, 삭제는 90일 tombstone). 다른 기기에서 바꾼 내용은 창이 다시 보일 때·25초마다 확인한다.
- 2026-12-03 확인: 이메일 로그인 켜짐, **가입 즉시 로그인**(`mailer_autoconfirm: true`), **카카오 제공자 켜짐**, Google 제공자는 꺼짐. `memo_inbox` 테이블은 아직 없음 → 지금은 메타데이터로 동작.

### 카카오 로그인 (2026-12-03 추가)

- 로그인 모달 최상단에 `카카오로 1초 시작`(`#FEE500`) 버튼 → `supabase.auth.signInWithOAuth({ provider:'kakao', options:{ redirectTo:'https://achiever2520.github.io/memo-inbox/' } })`, 그 아래 `또는 이메일로` 구분선 → 기존 로그인/회원가입 탭.
- 취소하거나 실패해서 `#error=…`로 돌아오면 모달을 다시 열어 한국어로 안내하고 해시는 지운다(`handleOAuthReturn`).
- **Supabase 대시보드 Authentication → URL Configuration → Redirect URLs**에 `https://achiever2520.github.io/memo-inbox/**`가 있어야 로그인 후 이 페이지로 돌아온다(없으면 `Site URL`로 떨어진다).

### `memo_inbox` 테이블 (선택, 만들면 2차 백업 활성화)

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

**라이브**: https://achiever2520.github.io/memo-inbox/ — 저장소 `achiever2520/memo-inbox`(public), `main`·`gh-pages` 두 브랜치에 같은 내용이 올라가 있고 Pages는 `gh-pages` 루트를 서빙한다(최근 커밋 `4b1377a` 카카오 로그인 버튼, 2026-12-03).

`sw.js`·`manifest.json`이 `./` 기준 상대 경로라서 하위 경로 배포도 된다.

```bash
# 예: GitHub Pages (저장소 이름은 사은 님 결정)
git init && git add -A && git commit -m "메모 인박스 v1"
git remote add origin https://github.com/achiever2520/<저장소>.git
git push -u origin main && git push origin main:gh-pages
```

배포 후 URL을 폰 사파리에서 열고 **공유 → 홈 화면에 추가**. 아이콘·이름이 잡히고, 열면 앱처럼 전체 화면으로 뜬다.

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

`index.html`의 `CATS` 배열 하나만 고치면 된다. 각 분류의 `kw`는 `{ "낱말": 가중치 }`이고, 점수가 가장 높은 분류가 1순위, 2순위는 점수가 2 이상이면서 1순위와 2점 이내일 때 붙는다. 점수를 고친 뒤 `python3 projects/memo-inbox/build_miniapp.py`로 미니앱에 반영한다.
