# project-stack-guide

프로젝트의 실제 코드와 설정을 분석해 **적용된 기술의 명세 + 프로젝트 맞춤 학습 가이드**를
탭형 HTML 한 장(`docs/guide/stack-guide.html`)으로 만드는 Claude Code 스킬 + Python CLI.

> A Claude Code skill that analyzes a project's real code and config, then generates a single
> navigable HTML debrief — technologies, where they are used, how a request flows, and what to learn first.

## 왜 필요한가

AI와 함께 빠르게 만든 프로젝트는 **돌아가지만 내가 설명할 수 없는 상태**가 되기 쉽습니다.
몇 달 뒤 고치려고 열면 "이 라이브러리가 왜 여기 있지", "로그인은 어디서 처리되지"부터 막힙니다.

이 스킬은 일반적인 기술 소개를 하지 않습니다. 기준은 하나입니다:

> **"이 프로젝트에서 어떻게 쓰였는가"**
> 인증 라이브러리 설명으로 끝내지 않고 — 로그인은 어느 파일에서 처리하고 → 상태는 어디에 저장되며
> → 만료 시간을 바꾸려면 무엇을 수정하는지까지 파일 경로로 연결합니다.

**사실과 추정을 섞지 않습니다.** 패키지·버전·적용 파일·환경변수 키는 스캐너가 파일에서 뽑은 **확인된 사실**이고,
"왜 이 기술인가" 같은 판단은 `추정` 배지 + 근거 한 줄과 함께만 씁니다. 근거를 못 대면 비우고 `보완필요`에 올립니다.

## 설치

Claude Code와 Python 3.8+ 가 있으면 됩니다. **추가 pip 설치 없음** (표준 라이브러리만 사용).

**Windows (PowerShell)**

```powershell
git clone https://github.com/seamoon23/project-stack-guide.git "$env:USERPROFILE\.claude\skills\project-stack-guide"
```

**macOS / Linux**

```bash
git clone https://github.com/seamoon23/project-stack-guide.git ~/.claude/skills/project-stack-guide
```

팀 공유는 프로젝트 저장소의 `.claude/skills/project-stack-guide/`에 파일을 복사해 커밋하면 됩니다. 업데이트는 설치 폴더에서 `git pull`.

## 사용법

| 명령 | 동작 | 파일 변경 |
| --- | --- | --- |
| `/project-stack-guide scan` | 스캔만: 감지된 기술·버전·적용 파일 표 + 커버리지 보고. 처음이면 이것부터 | 없음 |
| `/project-stack-guide` | 스캔 → 목차·서술 계획표 제시 → **승인 후에만** 생성 | 승인 후에만 |
| `/project-stack-guide update` | 이전 스캔과 비교해 변경된 기술만 서술 갱신 후 재생성 | 승인 후에만 |
| `/project-stack-guide audit` | 문서-코드 드리프트 점검(버전 어긋남·사라진 경로·미기재 의존성) | 없음 (보고만) |

CLI 로 직접 쓸 수도 있습니다.

```bash
python scripts/run.py --root <프로젝트루트> --scan-only   # 스캔만 (stack.json)
python scripts/run.py --root <프로젝트루트>              # HTML 생성
python scripts/run.py --root <프로젝트루트> --verify      # 문서 안 파일 경로 실존 검사
python scripts/run.py --root <프로젝트루트> --audit       # 드리프트 점검
```

종료코드: `0` 생성/갱신 · `10` 변경 없음(파일 미변경) · `1` 오류 → CI 에서 `10` 은 성공으로 처리할 것.

## 결과물 — 탭 5개 한 장

외부 CSS·JS 의존이 없는 단일 HTML 이라 브라우저로 바로 열리고, 폐쇄망·오프라인에서도 그대로 동작합니다.

| 탭 | 보여줄 내용 |
| --- | --- |
| **한눈에 보기** | 프로젝트 목적·주요 기능·기술 스택 배지(핵심/보조/개발도구)·디렉터리 구조·규모 |
| **적용 기술** | 기술 1개 = 카드 1개. 역할 / 확인된 버전 / 출처 매니페스트 / 실제 사용 파일 / 설정 위치 / 대안 |
| **동작 이해** | 진입점 → 라우팅·API → 상태관리 → 데이터 접근 → DB. 대표 기능을 파일 경로로 따라간다 |
| **따라 배우기** | 선수 지식 → 핵심 개념 3~7개 → 읽을 코드 순서 → 작은 수정 실습 (5분/30분/직접 수정) |
| **실행·수정** | 실행 명령(복사 버튼) · 환경변수 키 · 자주 바꾸는 지점 · 유지보수 주의사항 |

공통: 전체 탭 검색 · 파일 경로/명령어 복사 버튼 · 학습 체크박스(localStorage) · 분석 기준일·기준 커밋 표시 · 다크모드 자동.

## 무엇을 읽나

| 생태계 | 읽는 파일 |
| --- | --- |
| Node/JS·TS | `package.json` + 락파일(`package-lock.json`·`yarn.lock`·`pnpm-lock.yaml`), `tsconfig.json`, `next.config.*`·`vite.config.*` |
| Python | `requirements*.txt`, `pyproject.toml`, `poetry.lock`, `Pipfile.lock` |
| Java | `pom.xml`(properties 치환), `build.gradle(.kts)` · 사용처는 소스 / 설정에서만 / 선언만 / 확인 필요로 구분 |
| Go · Rust · PHP | `go.mod`, `Cargo.toml`·`Cargo.lock`, `composer.json`·`composer.lock` |
| 공통 | `.env.example`(**키 이름만**), `Dockerfile`·`docker-compose.yml`, CI 워크플로, `README` |

**락파일이 있으면 락파일 버전이 우선입니다.** 매니페스트의 `^1.2.0` 같은 범위는 실제 설치 버전이 아니므로
확정할 수 없으면 범위 표기 그대로 두고 `(범위)`를 덧붙입니다. 임의로 특정 버전을 적지 않습니다.

## 안전 원칙

1. **쓰기는 `docs/guide/` 아래로 한정** — 소스·설정·기존 문서는 읽기만. 이름이 겹치면 덮어쓰지 않고 합의
2. **승인 전 변경 없음** — 목차·서술 계획표를 먼저 제시하고 승인 후에만 생성
3. **사실과 추정 분리** — 파일에서 읽은 것만 사실. 추정은 배지 + 근거 필수, 근거 없으면 비움
4. **비밀값 금지** — `.env` 의 **키 이름만**. 값·토큰·접속 문자열은 스캔 결과와 문서 어디에도 남기지 않음
5. **실측 보고** — 기술 수·스캔 파일 수·채움/추정/비움 개수·기준 커밋을 보고에 포함

## 자매 스킬과 헷갈리지 않기

| 스킬 | 무엇을 만드나 | 읽는 사람 |
| --- | --- | --- |
| `project-artifacts` | SI 제출용 정의서·ERD (xlsx/mmd) | **발주처** — 스키마·프로그램 목록 중심 |
| **project-stack-guide** | 기술 가이드·학습 문서 (HTML) | **나와 동료** — 기술·흐름·학습 중심 |
| `project-md-slim` | `guide-*.md` 참조 문서 | **AI** — Claude 가 읽는 지침 |

출력 폴더 `docs/guide/` 를 `project-md-slim` 과 공유하지만 파일명이 겹치지 않습니다(`guide-*.md` vs `stack-guide.html`).

## 작성자 환경과 내 환경이 다를 때

이 스킬과 문서는 아래 환경에서 만들고 실측했습니다(2026-09). 다른 PC에서는 표의 오른쪽대로 맞추면 됩니다.

**작성자 환경**
- OS·셸: Windows 11, Windows PowerShell 5.1(+Git Bash 병행). 문서 폴더가 OneDrive 로 리디렉션됨.
- IDE: VS Code + Claude Code 확장. 스킬은 개인 폴더(`~/.claude/skills`)에 설치.
- Python: `python` 3.8.5 · `py` 런처로 3.10.1 병존. **추가 패키지 설치 없이 표준 라이브러리만** 쓰도록 만들었다(폐쇄망 대비).
- 대상 프로젝트: ① 바이브코딩으로 만든 개인 웹앱(Next.js·Supabase 계열) ② 레거시 eGovFrame(Spring 3.2/4.0) WAR 단일모듈. 두 성격을 같은 스킬로 다루려고 매니페스트 파서를 생태계별로 분리했다.
- 출력 위치는 `project-workspace-setup` 3분할 구조의 `docs/guide/`(git 추적) 기준.

**다르면 이렇게**

| 내 환경 | 조치 |
| --- | --- |
| `python` 이 PATH 에 없음 (Windows) | `py scripts/run.py …` 로 실행. 또는 Microsoft Store 파이썬 대신 python.org 설치본 사용 |
| Python 이 3.8 미만 | 미검증 — f-string·`pathlib`·`typing` 사용. 3.8+ 로 올리는 것을 권함 |
| `docs/guide/` 가 없는 저장소 | 스캔은 그대로 되고, 출력 위치만 합의해 `--out <경로>` 로 지정 |
| 모노레포(워크스페이스 여러 개) | 패키지별로 `--root <서브패키지>` 를 나눠 실행. 루트 하나로 합치면 카드가 뒤섞인다 |
| 락파일이 커밋되지 않은 저장소 | 버전이 범위 표기(`^1.2.0`)로만 나온다 — `(범위)` 표기를 그대로 쓰고 확정하지 않음 |
| 폐쇄망 PC | 그대로 동작(네트워크 접근 없음). 스킬 자체는 ZIP 반입 |
| 한글·공백 경로 | 동작하지만 출력 HTML 의 경로 표시가 길어진다. 문서 경로는 ASCII 권장 |
| git 저장소가 아님 | 기준 커밋 표시가 비고 `update` 비교 기준이 약해진다 — `git init` 후 사용 권장 |

## 구성

```
scripts/scan_stack.py       매니페스트·설정·소스 스캔 → stack.json (사실만)
scripts/java_packages.py    Java 의존성 → 패키지 대응표 (jar 로 확인한 것만)
scripts/build_guide.py      stack.json + guide.json → 단일 HTML
scripts/run.py              오케스트레이션 (--scan-only / --verify / --audit)
templates/guide.template.html   탭 5개 셸 (CSS·JS 인라인)
templates/guide.example.json    서술 스키마 + confidence 예시
tests/run_test.py · tests/fixture*/  픽스처 end-to-end 검증
docs/design_2026-09-11.md   설계 근거 (이름 후보 비교·사실/추정 분리 이유·세트 경계)
```

## 테스트

```bash
python tests/run_test.py
```

픽스처 프로젝트로 스캔(기술·버전·사용 파일 검출) → HTML 생성 → **무변경 재실행(종료코드 10, 파일 미변경)**
→ 의존성 추가 후 드리프트 검출 → 비밀값 미유출 → 파일 경로 실존 검사 → Maven 사용처 구분을 검증합니다.

## 관련 스킬 (project-* 세트)

- [project-workspace-setup](https://github.com/seamoon23/project-workspace-setup) — 저장소 3분할(dev/docs/works)·PROJECT.md 셋팅. 이 스킬의 출력 폴더 `docs/guide/`(git 추적)를 만들어 주는 자매 스킬
- [project-md-slim](https://github.com/seamoon23/project-md-slim) — 비대해진 지침 문서(`PROJECT.md`·`CLAUDE.md`)를 핵심 규칙 + 참조 문서로 분할. 같은 `docs/guide/` 를 쓰되 대상 독자가 AI
- [project-artifacts](https://github.com/seamoon23/project-artifacts) — SI 표준 산출물(테이블·컬럼·코드정의서, 프로그램설명서, ERD) 생성·갱신
- [project-dev-tomcat](https://github.com/seamoon23/project-dev-tomcat) — 프로젝트별 로컬 Tomcat 인스턴스를 만들고 빌드·배포·기동·로그를 `tc` 한 명령으로 관리. Windows 전용

다섯 스킬은 실행 의존성 없이 독립 동작합니다. 순서로는 셋팅(workspace-setup) → 지침 유지(md-slim)
→ 산출물 유지(artifacts) → **기술 복기(stack-guide)** 이고, 로컬 기동·배포(dev-tomcat)는 어느 단계에서든 병행합니다.

## License

MIT
