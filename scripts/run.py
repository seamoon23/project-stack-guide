#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""project-stack-guide 오케스트레이션.

  python run.py --root <루트>                # 스캔 → HTML 생성/갱신
  python run.py --root <루트> --scan-only    # 스캔·표만 (파일 변경 없음)
  python run.py --root <루트> --verify       # 문서 속 파일 경로 실존 검사
  python run.py --root <루트> --audit        # 문서-코드 드리프트 점검 (변경 없음)

종료코드: 0 생성/갱신 · 10 변경 없음 · 1 오류  (project-artifacts 와 같은 관례)

쓰기 범위는 <루트>/docs/guide/ 아래로 한정된다 (SKILL.md 안전 원칙 1).
  docs/guide/stack-guide.html          결과물
  docs/guide/.stack-guide/stack.json   확인된 사실 (다음 비교 기준)
  docs/guide/.stack-guide/guide.json   서술 (Claude 가 채운다)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_guide          # noqa: E402
import scan_stack           # noqa: E402

EXIT_OK, EXIT_NOCHANGE, EXIT_ERR = 0, 10, 1


def out_paths(root, out_dir=None):
    base = Path(out_dir) if out_dir else Path(root) / "docs" / "guide"
    data = base / ".stack-guide"
    return base / "stack-guide.html", data / "stack.json", data / "guide.json"


def load_json(path):
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def facts_only(data):
    """비교용 — 매 실행마다 달라지는 생성 시각은 제외한다."""
    d = dict(data)
    d.pop("generated_at", None)
    d.pop("git", None)
    return json.dumps(d, ensure_ascii=False, sort_keys=True)


def diff_report(old, new):
    """이전 스캔과의 차이. audit·update 의 근거가 된다."""
    ot = {t["name"]: t for t in old.get("technologies", [])}
    nt = {t["name"]: t for t in new.get("technologies", [])}
    added = sorted(set(nt) - set(ot))
    removed = sorted(set(ot) - set(nt))
    changed = [(n, ot[n]["version"], nt[n]["version"])
               for n in sorted(set(ot) & set(nt))
               if ot[n]["version"] != nt[n]["version"]]
    oe = {k["key"] for k in old.get("env_keys", [])}
    ne = {k["key"] for k in new.get("env_keys", [])}
    return {"added": added, "removed": removed, "changed": changed,
            "env_added": sorted(ne - oe), "env_removed": sorted(oe - ne)}


def verify_paths(root, stack, guide):
    """문서에 적힌 파일 경로가 실제로 있는지 대조 (SKILL.md 절차 5)."""
    index = set(stack.get("file_index") or [])
    missing = []
    for p in build_guide.collect_paths(guide):
        if p in index:
            continue
        if (Path(root) / p).exists():
            continue
        missing.append(p)
    return missing


def cmd_audit(root, stack_new, stack_old, guide):
    print("== audit — 문서와 코드의 어긋남 점검 (파일 변경 없음) ==")
    if not stack_old:
        print("이전 스캔 기록이 없습니다. 먼저 /project-stack-guide 로 생성하세요.")
        return EXIT_NOCHANGE
    d = diff_report(stack_old, stack_new)
    issues = 0
    for label, items in (("추가된 의존성(문서 미기재)", d["added"]),
                         ("사라진 의존성(문서에 남아 있음)", d["removed"]),
                         ("환경변수 키 추가", d["env_added"]),
                         ("환경변수 키 제거", d["env_removed"])):
        if items:
            issues += len(items)
            print("  [%s] %s" % (label, ", ".join(items)))
    for name, o, n in d["changed"]:
        issues += 1
        print("  [버전 변경] %s: %s → %s" % (name, o, n))

    missing = verify_paths(root, stack_new, guide)
    if missing:
        issues += len(missing)
        print("  [사라진 파일 경로] %s" % ", ".join(missing))

    notes = guide.get("tech_notes") or {}
    empty = [t["name"] for t in stack_new["technologies"]
             if not (notes.get(t["name"]) or {}).get("role")]
    if empty:
        print("  [서술 비어 있음] %d건: %s" % (len(empty), ", ".join(empty[:10])))

    print("드리프트 %d건%s" % (issues, " — 갱신이 필요합니다." if issues else " — 문서가 코드와 일치합니다."))
    return EXIT_OK if issues else EXIT_NOCHANGE


def main(argv=None):
    ap = argparse.ArgumentParser(description="프로젝트 기술 복기 & 학습 가이드 생성")
    ap.add_argument("--root", required=True, help="프로젝트 루트")
    ap.add_argument("--out", help="출력 폴더 (기본: <루트>/docs/guide)")
    ap.add_argument("--scan-only", action="store_true", help="스캔·표만, 파일 변경 없음")
    ap.add_argument("--verify", action="store_true", help="문서 속 파일 경로 실존 검사")
    ap.add_argument("--audit", action="store_true", help="문서-코드 드리프트 점검")
    ap.add_argument("--force", action="store_true", help="변경이 없어도 다시 생성")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    if not root.is_dir():
        print("오류: 경로를 찾을 수 없습니다 — %s" % root)
        return EXIT_ERR

    html_path, stack_path, guide_path = out_paths(root, a.out)
    # 자기 산출물은 스캔에서 뺀다 — 넣으면 파일 수가 매번 달라져 '변경 없음' 이 성립하지 않는다
    try:
        self_out = html_path.parent.relative_to(root).as_posix()
        exclude = [self_out]
    except ValueError:
        exclude = []
    try:
        new = scan_stack.scan(root, exclude)
    except SystemExit as e:
        print(e)
        return EXIT_ERR

    old = load_json(stack_path)
    guide = load_json(guide_path)

    if a.scan_only:
        scan_stack.print_table(new)
        if old:
            d = diff_report(old, new)
            if any(d.values()):
                print("\n이전 스캔 대비: 추가 %d · 제거 %d · 버전변경 %d"
                      % (len(d["added"]), len(d["removed"]), len(d["changed"])))
        print("\n(파일을 변경하지 않았습니다 — 생성은 --scan-only 없이 실행)")
        return EXIT_OK

    if a.audit:
        return cmd_audit(root, new, old, guide)

    if a.verify:
        missing = verify_paths(root, new, guide)
        if missing:
            print("사라진 파일 경로 %d건: %s" % (len(missing), ", ".join(missing)))
            return EXIT_ERR
        print("파일 경로 검사 통과 — 서술에 적힌 경로 %d개 모두 존재"
              % len(build_guide.collect_paths(guide)))
        return EXIT_OK

    unchanged = old and facts_only(old) == facts_only(new) and html_path.is_file()
    if unchanged and not a.force:
        print("변경 없음 (기준 커밋 %s) — 파일을 다시 쓰지 않았습니다."
              % (new["git"].get("commit") or "git 아님"))
        return EXIT_NOCHANGE

    stack_path.parent.mkdir(parents=True, exist_ok=True)
    stack_path.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
    if not guide_path.is_file():
        # 서술 골격을 깔아둔다 — Claude 가 이 파일을 채운다
        tpl = Path(__file__).resolve().parent.parent / "templates" / "guide.example.json"
        skeleton = {"project": {"purpose": "", "features": []}, "tech_notes": {},
                    "flows": [], "learning": {}, "run": {}, "todo": [],
                    "_스키마예시": str(tpl)}
        guide_path.write_text(json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8")
        print("서술 골격 생성 → %s (스키마 예시: templates/guide.example.json)" % guide_path)

    html_text, stats = build_guide.build(new, guide)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_text, encoding="utf-8")

    c = new["counts"]
    g = new["git"]
    print("기술 %d종 감지 (핵심 %d / 보조 %d / 개발도구 %d) · 스캔 파일 %d개 · 기준 커밋 %s"
          % (c["tech_total"], c["core"], c["support"], c["devtool"],
             c["files_scanned"], g.get("commit") or "(git 아님)"))
    print("서술: 채움 %d / 추정 %d / 비움 %d" % (stats["filled"], stats["guessed"], stats["empty"]))
    print("탭 5개 생성 → %s (%.1f KB)"
          % (html_path, len(html_text.encode("utf-8")) / 1024))
    if old:
        d = diff_report(old, new)
        if any(d.values()):
            print("변경: 추가 %s · 제거 %s · 버전변경 %d건"
                  % (", ".join(d["added"]) or "0", ", ".join(d["removed"]) or "0",
                     len(d["changed"])))
    todo = []
    if new["unused_candidates"]:
        todo.append("미사용 후보 패키지 %d건(%s)"
                    % (len(new["unused_candidates"]), ", ".join(new["unused_candidates"][:5])))
    if new.get("usage_unknown"):
        todo.append("사용처 확인 필요 %d건(%s)"
                    % (len(new["usage_unknown"]), ", ".join(new["usage_unknown"][:5])))
    if stats["empty"]:
        todo.append("역할 서술 비어 있음 %d건" % stats["empty"])
    missing = verify_paths(root, new, guide)
    if missing:
        todo.append("사라진 파일 경로 %d건(%s)" % (len(missing), ", ".join(missing[:3])))
    if todo:
        print("보완필요: " + " · ".join(todo))
    return EXIT_OK


if __name__ == "__main__":
    scan_stack.setup_output()
    sys.exit(main())
