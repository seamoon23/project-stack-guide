#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""픽스처 프로젝트로 end-to-end 검증.

  python tests/run_test.py

검증 항목
  1. 스캔 — 기술·버전·사용 파일 검출, 락파일 버전 우선
  2. 생성 — 탭 5개 HTML, 서술 없이도 동작
  3. 무변경 재실행 — 종료코드 10, 파일 미변경(mtime·내용 동일)
  4. 드리프트 — 의존성 추가 시 audit 이 검출
  5. 비밀값 미유출 — 값이 문서에 들어가지 않음
  6. 경로 검증 — 서술의 파일 경로 실존 검사가 없는 경로를 잡아냄
  7. Maven 사용처 — 소스 사용 / 설정에서만 / 선언만 / 확인 필요 구분
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_guide   # noqa: E402
import run as runner # noqa: E402
import scan_stack    # noqa: E402

FIXTURE = HERE / "fixture"
MAVEN = HERE / "fixture-maven"
OUT = FIXTURE / "docs" / "guide"
DATA = OUT / ".stack-guide"
HTML = OUT / "stack-guide.html"
EXCLUDE = ["docs/guide"]        # run.py 와 같은 제외 규칙 (자기 산출물 배제)

fails = []


def scan():
    return scan_stack.scan(FIXTURE, EXCLUDE)


def check(cond, label, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (" — " + detail if detail else ""))
    if not cond:
        fails.append(label)
    return cond


def reset():
    if OUT.exists():
        shutil.rmtree(OUT)


def check_maven():
    print("### 9. Maven 사용처")
    st = scan_stack.scan(MAVEN)
    names = {t["name"]: t for t in st["technologies"]}
    java = "src/main/java/sample/"
    res = "src/main/resources/"
    jsp = "src/main/webapp/WEB-INF/jsp/notes.jsp"
    check(not any("pom.xml" in t["used_in"] for t in names.values()),
          "pom.xml 자체는 사용처가 아님")

    for name, want in (
        ("spring-webmvc", [java + "web/NoteController.java"]),
        ("commons-lang3", [java + "util/NoteExport.java", java + "web/NoteController.java"]),
        ("gson", [java + "util/NoteExport.java", jsp]),          # groupId 와 패키지가 다름
        ("poi-ooxml", [java + "util/NoteExport.java"]),
        ("json-simple", [java + "util/NoteExport.java"]),        # import 없이 전체 이름
        ("jstl", [jsp]),                                         # taglib uri
        ("junit", ["src/test/java/sample/NoteExportTest.java"]),
    ):
        t = names[name]
        check(t["used_in"] == want and t.get("usage") == "code", "소스 사용: " + name,
              "실제 %s %s" % (t.get("usage"), t["used_in"]))

    ds = res + "spring/context-datasource.xml"
    for name, want in (
        ("spring-jdbc", [ds]), ("commons-dbcp", [ds]),
        ("spring-tx", [ds]),                                     # <tx:...> 네임스페이스
        ("mysql-connector-java", [res + "db.properties"]),       # 드라이버 클래스
        ("postgresql", [res + "db.properties"]),                 # jdbc URL
        ("log4j-core", [res + "log4j2.xml"]),
        ("mybatis", [res + "mapper/NoteMapper.xml"]),            # 매퍼 DTD
        ("commons-fileupload", [ds]),                            # Spring 업로드 클래스가 부름
    ):
        t = names[name]
        check(t["used_in_count"] == 0 and t.get("usage") == "config" and t.get("config_in") == want,
              "설정에서만: " + name, "실제 %s %s" % (t.get("usage"), t.get("config_in")))

    # poi 는 poi-ooxml 의 import 로 세지 않고, 주석·로거 이름·안 쓰는 네임스페이스도 세지 않는다
    declared = ["commons-io", "poi", "quartz", "spring-aop"]
    check(sorted(n for n, t in names.items() if t.get("usage") == "declared") == declared,
          "선언만 된 의존성 구분")
    check(sorted(st["unused_candidates"]) == declared, "미사용 후보는 '선언만'과 같음",
          ", ".join(st["unused_candidates"]))
    unknown = ["commons-io-helper", "internal-sdk"]
    check(sorted(n for n, t in names.items() if t.get("usage") == "unknown") == unknown,
          "패키지를 모르면 '확인 필요'")
    check(sorted(st.get("usage_unknown") or []) == unknown, "확인 필요 목록 기록")

    page, _ = build_guide.build(st, {})
    check("설정에서만 사용" in page and "사용처 확인 필요" in page, "HTML 에 구분 표시")
    check("localhost:5432" not in json.dumps(st, ensure_ascii=False), "접속 문자열은 담지 않음")
    npm = scan()
    check("usage_unknown" not in npm and not any("usage" in t for t in npm["technologies"]),
          "npm 결과에는 새 항목이 생기지 않음")


def main():
    print("### 0. 초기화")
    reset()
    check(not HTML.exists(), "출력 폴더 정리됨")

    print("### 1. 스캔 (사실 추출)")
    st = scan()
    names = {t["name"]: t for t in st["technologies"]}
    check(st["counts"]["tech_total"] == 11, "기술 11종 감지",
          "실제 %d" % st["counts"]["tech_total"])
    check(names["next"]["version"] == "14.2.3" and not names["next"]["version_is_range"],
          "락파일이 범위(^14.2.3)를 14.2.3 으로 확정",
          "%s" % names["next"]["version"])
    check(names["next"].get("locked_by") == "package-lock.json", "버전 확정 출처 기록")
    check(names["zod"]["version"] == "3.23.8" and not names["zod"]["version_is_range"],
          "정확 버전 표기는 범위 아님")
    check(names["@supabase/supabase-js"]["used_in_count"] >= 2,
          "@scope/pkg 사용처 추적", "%d개" % names["@supabase/supabase-js"]["used_in_count"])
    check("src/app/page.tsx" in names["next"]["used_in"],
          "서브패스 import(next/link) 추적")
    check(names["react-dom"]["used_in_count"] >= 1, "react-dom/client 추적")
    check(names["typescript"]["category"] == "개발도구", "devDependencies → 개발도구 분류")
    check(names["next"]["category"] == "핵심", "프레임워크 → 핵심 분류")
    check(not st["unused_candidates"], "미사용 후보 0건",
          ", ".join(st["unused_candidates"]))

    env = {k["key"]: k for k in st["env_keys"]}
    check("SUPABASE_SERVICE_ROLE_KEY" in env, "환경변수 키 수집")
    check("src/app/api/notes/route.ts" in env["SUPABASE_SERVICE_ROLE_KEY"]["used_in"],
          "환경변수 사용 위치 추적")
    check(all("value" not in k and "값" not in json.dumps(k, ensure_ascii=False)
              for k in st["env_keys"]), "환경변수 값은 수집하지 않음")

    print("### 2. 생성 (서술 없이 사실만)")
    rc = runner.main(["--root", str(FIXTURE)])
    check(rc == 0, "종료코드 0", "실제 %d" % rc)
    check(HTML.is_file(), "HTML 생성")
    text = HTML.read_text(encoding="utf-8")
    for pid in ("p-over", "p-tech", "p-flow", "p-learn", "p-run"):
        check('id="%s"' % pid in text, "탭 패널 %s 존재" % pid)
    check("{{" not in text, "치환되지 않은 플레이스홀더 없음")
    check(text.count('class="badge-todo"') > 0, "비어 있는 서술은 '확인 필요' 로 표시")
    check((DATA / "guide.json").is_file(), "서술 골격 자동 생성")

    print("### 3. 무변경 재실행 (종료코드 10, 파일 미변경)")
    before = HTML.read_bytes()
    rc = runner.main(["--root", str(FIXTURE)])
    check(rc == 10, "종료코드 10", "실제 %d" % rc)
    check(HTML.read_bytes() == before, "HTML 재작성 안 함")

    print("### 4. 서술 반영 (추정 배지·흐름·학습·복사 버튼)")
    shutil.copyfile(ROOT / "templates" / "guide.example.json", DATA / "guide.json")
    rc = runner.main(["--root", str(FIXTURE), "--force"])
    check(rc == 0, "서술 반영 후 재생성")
    text = HTML.read_text(encoding="utf-8")
    check('class="badge-guess"' in text, "추정 배지 렌더링")
    check("메모 저장" in text, "흐름 제목 렌더링")
    check('data-key="c-' in text, "학습 체크박스 생성")
    check('class="copy"' in text and 'id="cmd-0"' in text, "명령 복사 버튼 생성")
    check("SUPABASE_SERVICE_ROLE_KEY" in text, "환경변수 키 표기")

    print("### 5. 비밀값 미유출")
    # 픽스처 .env.example 은 값이 비어 있으므로, 값이 있는 상태를 만들어 확인한다
    envp = FIXTURE / ".env.example"
    original = envp.read_text(encoding="utf-8")
    try:
        envp.write_text(original.replace("SESSION_MAX_AGE=", "SESSION_MAX_AGE=super-secret-42"),
                        encoding="utf-8")
        st2 = scan()
        blob = json.dumps(st2, ensure_ascii=False)
        check("super-secret-42" not in blob, "스캔 결과에 값이 들어가지 않음")
        html2, _ = build_guide.build(st2, json.loads((DATA / "guide.json").read_text(encoding="utf-8")))
        check("super-secret-42" not in html2, "HTML 에 값이 들어가지 않음")
        check("SESSION_MAX_AGE" in html2, "키 이름은 표기됨")
    finally:
        envp.write_text(original, encoding="utf-8")

    print("### 6. 드리프트 검출 (의존성 추가)")
    pkg = FIXTURE / "package.json"
    orig_pkg = pkg.read_text(encoding="utf-8")
    try:
        data = json.loads(orig_pkg)
        data["dependencies"]["clsx"] = "^2.1.1"
        pkg.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rc = runner.main(["--root", str(FIXTURE), "--audit"])
        check(rc == 0, "audit 이 드리프트를 종료코드 0 으로 보고", "실제 %d" % rc)
        st3 = scan()
        old = json.loads((DATA / "stack.json").read_text(encoding="utf-8"))
        d = runner.diff_report(old, st3)
        check(d["added"] == ["clsx"], "추가된 의존성 검출", str(d["added"]))
        check("clsx" in st3["unused_candidates"], "import 0건 → 미사용 후보")
    finally:
        pkg.write_text(orig_pkg, encoding="utf-8")

    print("### 7. 경로 검증 (없는 경로를 잡아내는가)")
    guide = json.loads((DATA / "guide.json").read_text(encoding="utf-8"))
    check(runner.verify_paths(FIXTURE, scan(), guide) == [],
          "정상 서술은 경로 누락 0건")
    broken = json.loads(json.dumps(guide, ensure_ascii=False))
    broken["flows"][0]["steps"][0]["file"] = "src/app/없는파일.tsx"
    missing = runner.verify_paths(FIXTURE, scan(), broken)
    check(missing == ["src/app/없는파일.tsx"], "사라진 경로 검출", str(missing))

    print("### 8. 정리 후 재현성")
    rc = runner.main(["--root", str(FIXTURE), "--force"])
    check(rc == 0, "최종 재생성 성공")
    check_maven()
    print("")
    if fails:
        print("실패 %d건: %s" % (len(fails), " / ".join(fails)))
        return 1
    print("전체 통과 — HTML %.1f KB" % (HTML.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    scan_stack.setup_output()
    sys.exit(main())
