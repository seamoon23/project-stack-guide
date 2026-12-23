#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""stack.json(사실) + guide.json(서술) → 탭형 HTML 한 장.

서술이 비어 있어도 사실만으로 문서가 나온다. 비어 있는 자리는 '확인 필요' 배지로
드러내서, 채워야 할 곳이 눈에 보이게 한다 (SKILL.md '사실과 추정' 절).

단독 실행:
  python build_guide.py --stack stack.json [--guide guide.json] --out stack-guide.html
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "guide.template.html"


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or "x"


def badge(conf):
    """확인/추정/비움 표기 — 신뢰 등급을 시각적으로 분리한다."""
    if conf == "추정":
        return ' <span class="badge-guess">추정</span>'
    if conf == "확인":
        return ""
    return ' <span class="badge-todo">확인 필요</span>'


# ── 탭 1: 한눈에 보기 ────────────────────────────────────────────────────────

def panel_overview(st, gd):
    proj = gd.get("project") or {}
    c = st["counts"]
    o = ['<section id="p-over" role="tabpanel" aria-labelledby="t-over">']
    o.append("<h2>이 프로젝트는 무엇인가</h2>")
    if proj.get("purpose"):
        o.append('<p data-search>%s</p>' % esc(proj["purpose"]))
    else:
        o.append('<p data-search class="muted">목적이 아직 채워지지 않았습니다.%s</p>' % badge(None))
    if proj.get("features"):
        o.append("<h3>주요 기능</h3><ul data-search>")
        o += ["<li>%s</li>" % esc(f) for f in proj["features"]]
        o.append("</ul>")
    if proj.get("note"):
        o.append('<div class="note" data-search>%s</div>' % esc(proj["note"]))

    o.append("<h2>기술 스택</h2>")
    for cat, cls in (("핵심", "core"), ("보조", ""), ("개발도구", "dev")):
        group = [t for t in st["technologies"] if t["category"] == cat]
        if not group:
            continue
        o.append('<h3>%s <span class="ver">%d종</span></h3><div class="chips">' % (esc(cat), len(group)))
        for t in group:
            ver = esc(t["version"]) + (" (범위)" if t["version_is_range"] else "")
            o.append('<span class="chip%s" data-search>%s<span class="v">%s</span></span>'
                     % ((" " + cls) if cls else "", esc(t["name"]), ver))
        o.append("</div>")

    o.append("<h2>규모</h2>")
    o.append('<dl class="kv">')
    o.append("<dt>파일</dt><dd>전체 %d개 · 소스 스캔 %d개</dd>" % (c["files_total"], c["files_scanned"]))
    if st.get("languages"):
        langs = " · ".join("%s %d" % (esc(l["name"]), l["files"]) for l in st["languages"][:8])
        o.append("<dt>언어</dt><dd>%s</dd>" % langs)
    o.append("<dt>매니페스트</dt><dd>%s</dd>"
             % (", ".join("<code>%s</code>" % esc(m["file"]) for m in st["manifests"]) or "없음"))
    o.append("<dt>락파일</dt><dd>%s</dd>"
             % (", ".join("<code>%s</code>" % esc(f) for f in st["lockfiles"])
                or "없음 — 버전이 범위 표기로 남습니다"))
    o.append("</dl>")

    if st.get("tree"):
        o.append("<h2>디렉터리 구조</h2>")
        o.append('<div class="tablewrap"><table><tr><th>경로</th><th>파일 수</th></tr>')
        for row in st["tree"][:20]:
            o.append('<tr data-search><td><code>%s</code></td><td class="c">%d</td></tr>'
                     % (esc(row["path"]), row["files"]))
        o.append("</table></div>")

    if st.get("configs"):
        o.append("<h2>설정 파일</h2><p class='muted'>동작을 바꿀 때 먼저 열어보는 파일들입니다.</p><div class='chips'>")
        o += ['<span class="chip" data-search><code>%s</code></span>' % esc(f) for f in st["configs"]]
        o.append("</div>")

    o.append("</section>")
    return "\n".join(o)


def usage_html(t):
    """'사용 파일' 칸. usage 는 Java 의존성에만 있다 (scan_stack.java_usage)."""
    if t["used_in_count"]:
        return "%d개" % t["used_in_count"]
    kind = t.get("usage")
    if kind == "config":
        return "소스 0개 · <b>설정에서만 사용</b> %d개" % t["config_in_count"]
    if kind == "unknown":
        return ("<b>사용처 확인 필요</b> — 이 의존성이 제공하는 패키지를 확정할 수 없거나 "
                "실행 중에 연결되는 의존성이라 세지 않았습니다")
    if kind == "declared":
        return "<b>선언만 있음</b> — 소스와 설정에서 참조 0건 (다른 라이브러리가 대신 부르는 경우는 보이지 않습니다)"
    return "<b>import 0건</b> — 미사용 후보이거나 설정·CLI 로만 쓰입니다"


# ── 탭 2: 적용 기술 ─────────────────────────────────────────────────────────

def panel_tech(st, gd):
    notes = gd.get("tech_notes") or {}
    o = ['<section id="p-tech" role="tabpanel" aria-labelledby="t-tech" hidden>']
    o.append("<h2>적용 기술 — 기술 1개 = 카드 1개</h2>")
    o.append('<p class="muted">버전·출처·사용 파일은 파일에서 읽은 <b>확인된 사실</b>입니다. '
             '역할과 선택 이유는 코드를 읽고 쓴 서술이며, 확정할 수 없는 것은 '
             '<span class="badge-guess">추정</span> 또는 '
             '<span class="badge-todo">확인 필요</span>로 표시됩니다.</p>')

    order = {"핵심": 0, "보조": 1, "개발도구": 2}
    techs = sorted(st["technologies"],
                   key=lambda t: (order.get(t["category"], 9), -t["used_in_count"], t["name"].lower()))
    for t in techs:
        n = notes.get(t["name"]) or {}
        cls = {"핵심": " core", "개발도구": " dev"}.get(t["category"], "")
        ver = esc(t["version"]) + (" (범위)" if t["version_is_range"] else "")
        o.append('<div class="card" data-search>')
        o.append('<h3>%s <span class="tag%s">%s</span> <span class="ver">%s</span></h3>'
                 % (esc(t["name"]), cls, esc(t["category"]), ver))
        if n.get("role"):
            o.append("<p>%s</p>" % esc(n["role"]))
        else:
            o.append('<p class="muted">이 프로젝트에서의 역할이 아직 정리되지 않았습니다.%s</p>' % badge(None))
        o.append('<dl class="kv">')
        src = "<code>%s</code>" % esc(t["source"]) if t["source"] else "—"
        if t.get("locked_by"):
            src += " · 버전 확정: <code>%s</code>" % esc(t["locked_by"])
        elif t["version_is_range"]:
            src += " · <b>범위 표기</b>(락파일 없음 — 실제 설치 버전 아님)"
        o.append("<dt>출처</dt><dd>%s</dd>" % src)
        if t.get("group"):
            o.append("<dt>groupId</dt><dd><code>%s</code></dd>" % esc(t["group"]))
        o.append("<dt>사용 파일</dt><dd>%s</dd>" % usage_html(t))
        if n.get("alternatives"):
            o.append("<dt>대안</dt><dd>%s</dd>"
                     % esc(" · ".join(str(a) for a in n["alternatives"])))
        if n.get("why"):
            o.append("<dt>선택 이유</dt><dd>%s%s%s</dd>" % (
                esc(n["why"]), badge(n.get("confidence")),
                ('<br><span class="muted">근거: %s</span>' % esc(n["basis"])) if n.get("basis") else ""))
        elif n.get("basis"):
            o.append('<dt>선택 이유</dt><dd><span class="muted">%s</span>%s</dd>'
                     % (esc(n["basis"]), badge(None)))
        o.append("</dl>")
        used, total = t["used_in"], t["used_in_count"]
        if t.get("usage") == "config":
            used, total = t["config_in"], t["config_in_count"]
        if used:
            shown = used[:12]
            o.append('<ul class="filelist">')
            o += ["<li>%s</li>" % esc(f) for f in shown]
            if total > len(shown):
                o.append('<li>… 외 %d개</li>' % (total - len(shown)))
            o.append("</ul>")
        o.append("</div>")

    if st.get("unused_candidates"):
        o.append("<h2>미사용 후보</h2>")
        java = any("usage" in t for t in st["technologies"])
        o.append('<div class="warn" data-search><strong>⚠ import 0건인 런타임 의존:</strong> %s<br>'
                 '설정 파일이나 CLI 로만 쓰이는 경우도 있으니 <b>지우기 전에 반드시 확인</b>하세요. '
                 '스캐너는 <code>import</code>·<code>require</code> 구문만 봅니다.%s</div>'
                 % (", ".join("<code>%s</code>" % esc(x) for x in st["unused_candidates"]),
                    " Java 의존성은 설정 파일의 클래스 이름까지 보지만, "
                    "다른 라이브러리가 대신 부르는 경우는 보이지 않습니다." if java else ""))
    o.append("</section>")
    return "\n".join(o)


# ── 탭 3: 동작 이해 ─────────────────────────────────────────────────────────

def panel_flow(st, gd):
    flows = gd.get("flows") or []
    o = ['<section id="p-flow" role="tabpanel" aria-labelledby="t-flow" hidden>']
    o.append("<h2>동작 이해 — 요청이 지나가는 길</h2>")
    if not flows:
        o.append('<p class="muted">흐름 추적이 아직 채워지지 않았습니다.%s<br>'
                 '대표 기능 1~3개를 골라 진입점 → API → 상태 → DB 순서로, '
                 '각 단계의 <b>실제 파일 경로</b>와 함께 적습니다.</p>' % badge(None))
    for i, fl in enumerate(flows):
        o.append('<div class="card" data-search>')
        o.append("<h3>%s</h3>" % esc(fl.get("title") or "흐름 %d" % (i + 1)))
        o.append('<ol class="flow">')
        for step in fl.get("steps") or []:
            line = "<li><b>%s</b>" % esc(step.get("what", ""))
            if step.get("file"):
                line += '<br><span class="step-file">%s</span>' % esc(step["file"])
            if step.get("detail"):
                line += '<br><span class="muted">%s</span>' % esc(step["detail"])
            o.append(line + "</li>")
        o.append("</ol></div>")
    o.append("</section>")
    return "\n".join(o)


# ── 탭 4: 따라 배우기 ───────────────────────────────────────────────────────

def panel_learn(st, gd):
    L = gd.get("learning") or {}
    o = ['<section id="p-learn" role="tabpanel" aria-labelledby="t-learn" hidden>']
    o.append("<h2>따라 배우기</h2>")
    o.append('<p class="muted">일반 커리큘럼이 아니라 <b>이 프로젝트를 이해하는 데 필요한 것만</b> 골랐습니다. '
             '체크는 브라우저에 저장되어 다시 열어도 남습니다.</p>')

    if L.get("prerequisites"):
        o.append("<h3>선수 지식</h3><ul data-search>")
        o += ["<li>%s</li>" % esc(x) for x in L["prerequisites"]]
        o.append("</ul>")

    concepts = L.get("concepts") or []
    o.append("<h2>핵심 개념 — 이것만 먼저</h2>")
    if not concepts:
        o.append('<p class="muted">개념 목록이 아직 채워지지 않았습니다.%s (권장 3~7개)</p>' % badge(None))
    else:
        o.append('<ul class="learn">')
        for c in concepts:
            body = "<b>%s</b>" % esc(c.get("name", ""))
            if c.get("why"):
                body += "<br>%s" % esc(c["why"])
            if c.get("where"):
                body += '<br><span class="step-file">%s</span>' % esc(c["where"])
            o.append('<li data-search><input type="checkbox" data-key="c-%s" '
                     'aria-label="개념 학습 완료"><div>%s</div></li>' % (slug(c.get("name", "")), body))
        o.append("</ul>")

    reading = L.get("reading_order") or []
    if reading:
        o.append("<h2>코드 읽는 순서</h2>")
        o.append('<ol class="flow" data-search>')
        for r in reading:
            o.append('<li><span class="step-file">%s</span><br><span class="muted">%s</span></li>'
                     % (esc(r.get("file", "")), esc(r.get("why", ""))))
        o.append("</ol>")

    ex = L.get("exercises") or []
    o.append("<h2>직접 수정해보기</h2>")
    if not ex:
        o.append('<p class="muted">실습 과제가 아직 채워지지 않았습니다.%s '
                 '되돌리기 쉬운 것부터(문구·상수 → 필드 추가 → 엔드포인트 추가)</p>' % badge(None))
    else:
        o.append('<ul class="learn">')
        for i, e in enumerate(ex):
            body = '<span class="tag">%s</span> %s' % (esc(e.get("level", "")), esc(e.get("task", "")))
            if e.get("file"):
                body += '<br><span class="step-file">%s</span>' % esc(e["file"])
            if e.get("hint"):
                body += '<br><span class="muted">힌트: %s</span>' % esc(e["hint"])
            o.append('<li data-search><input type="checkbox" data-key="e-%d" '
                     'aria-label="실습 완료"><div>%s</div></li>' % (i, body))
        o.append("</ul>")
        o.append('<div class="note">실습 전에 <code>git status</code> 로 깨끗한 상태인지 확인하세요. '
                 '되돌릴 때는 <code>git checkout -- &lt;파일&gt;</code> 한 줄입니다.</div>')
    o.append("</section>")
    return "\n".join(o)


# ── 탭 5: 실행·수정 ─────────────────────────────────────────────────────────

def panel_run(st, gd):
    R = gd.get("run") or {}
    o = ['<section id="p-run" role="tabpanel" aria-labelledby="t-run" hidden>']
    o.append("<h2>실행</h2>")

    cmds = list(R.get("commands") or [])
    if not cmds and st.get("scripts"):
        # 서술이 비어도 package.json scripts 라는 '사실'로 실행 방법은 채울 수 있다
        for name, body in st["scripts"].items():
            cmds.append({"label": "npm run %s → %s" % (name, body), "cmd": "npm run %s" % name})
    if not cmds:
        o.append('<p class="muted">실행 명령이 아직 채워지지 않았습니다.%s</p>' % badge(None))
    for i, c in enumerate(cmds):
        o.append('<div class="codehead" data-search><span class="label">%s</span>'
                 '<button class="copy" data-t="cmd-%d">복사</button></div>'
                 % (esc(c.get("label", "")), i))
        o.append('<pre id="cmd-%d"><code>%s</code></pre>' % (i, esc(c.get("cmd", ""))))

    if st.get("package_manager"):
        o.append('<p class="muted">이 저장소가 지정한 패키지 매니저: <code>%s</code></p>'
                 % esc(st["package_manager"]))

    o.append("<h2>환경변수</h2>")
    if not st.get("env_keys"):
        o.append('<p class="muted">감지된 환경변수 키가 없습니다.</p>')
    else:
        o.append('<div class="warn">값은 이 문서에 담지 않습니다 — <b>키 이름만</b> 수집합니다. '
                 '실제 값은 <code>.env</code>(git 제외)에 두세요.</div>')
        o.append('<div class="tablewrap"><table><tr><th>키</th><th>선언</th><th>사용 위치</th></tr>')
        for k in st["env_keys"]:
            used = ", ".join("<code>%s</code>" % esc(f) for f in k["used_in"][:4])
            if len(k["used_in"]) > 4:
                used += " 외 %d" % (len(k["used_in"]) - 4)
            o.append('<tr data-search><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
                esc(k["key"]),
                ", ".join("<code>%s</code>" % esc(f) for f in k["declared_in"]) or "—",
                used or "—"))
        o.append("</table></div>")
        undeclared = [k["key"] for k in st["env_keys"] if k["used_in"] and not k["declared_in"]]
        if undeclared:
            o.append('<div class="warn" data-search><strong>⚠ 코드에서 쓰는데 예시 파일에 없는 키:</strong> %s<br>'
                     '새 PC에서 실행할 때 원인 모를 오류가 나는 지점입니다 — '
                     '<code>.env.example</code> 에 키를 추가해 두세요.</div>'
                     % ", ".join("<code>%s</code>" % esc(x) for x in undeclared))

    if R.get("hotspots"):
        o.append("<h2>자주 바꾸는 지점</h2>")
        o.append('<div class="tablewrap"><table><tr><th>바꿀 것</th><th>파일</th></tr>')
        for h in R["hotspots"]:
            o.append('<tr data-search><td>%s</td><td><code>%s</code></td></tr>'
                     % (esc(h.get("what", "")), esc(h.get("where", ""))))
        o.append("</table></div>")

    o.append("<h2>유지보수 주의사항</h2>")
    cautions = list(R.get("cautions") or [])
    pinned = [t for t in st["technologies"]
              if not t["version_is_range"] and not t.get("locked_by") and t["scope"] == "runtime"]
    if pinned:
        cautions.append({
            "level": "정보",
            "what": "버전이 고정된 런타임 의존: " + ", ".join(t["name"] for t in pinned[:8]),
            "why": "매니페스트에 범위 없이 적혀 있습니다. 올릴 때 API 변경을 확인하세요.",
        })
    if not cautions:
        o.append('<p class="muted">주의사항이 아직 채워지지 않았습니다.%s</p>' % badge(None))
    for c in cautions:
        cls = "warn" if c.get("level") in ("위험", "주의") else "note"
        o.append('<div class="%s" data-search><strong>%s</strong> %s%s</div>' % (
            cls, esc(c.get("level", "")), esc(c.get("what", "")),
            ('<br><span class="muted">%s</span>' % esc(c["why"])) if c.get("why") else ""))

    if gd.get("todo"):
        o.append("<h2>보완필요</h2><ul data-search>")
        o += ["<li>%s%s</li>" % (esc(x), badge(None)) for x in gd["todo"]]
        o.append("</ul>")
    o.append("</section>")
    return "\n".join(o)


# ── 조립 ────────────────────────────────────────────────────────────────────

def narrative_stats(st, gd):
    """채움 / 추정 / 비움 개수 — 실측 보고에 쓴다 (SKILL.md 안전 원칙 5)."""
    notes = gd.get("tech_notes") or {}
    filled = guessed = empty = 0
    for t in st["technologies"]:
        n = notes.get(t["name"]) or {}
        if not n.get("role"):
            empty += 1
        elif n.get("confidence") == "추정":
            guessed += 1
        else:
            filled += 1
    return {"filled": filled, "guessed": guessed, "empty": empty,
            "flows": len(gd.get("flows") or []),
            "concepts": len((gd.get("learning") or {}).get("concepts") or []),
            "exercises": len((gd.get("learning") or {}).get("exercises") or []),
            "todo": len(gd.get("todo") or [])}


def collect_paths(gd):
    """서술에 적힌 파일 경로를 모은다 — run.py --verify 가 실존을 검사한다."""
    paths = set()
    for fl in gd.get("flows") or []:
        for step in fl.get("steps") or []:
            if step.get("file"):
                paths.add(step["file"])
    L = gd.get("learning") or {}
    for r in L.get("reading_order") or []:
        if r.get("file"):
            paths.add(r["file"])
    for e in L.get("exercises") or []:
        if e.get("file"):
            paths.add(e["file"])
    for c in L.get("concepts") or []:
        for frag in re.split(r"[↔,]", str(c.get("where") or "")):
            frag = re.sub(r"\(.*?\)", "", frag).strip()
            if frag and "/" in frag:
                paths.add(frag)
    for h in (gd.get("run") or {}).get("hotspots") or []:
        if h.get("where"):
            paths.add(h["where"])
    return sorted(paths)


def build(st, gd):
    tpl = TEMPLATE.read_text(encoding="utf-8")
    g = st.get("git") or {}
    proj = esc(st.get("project_name") or st.get("root") or "프로젝트")
    c = st["counts"]
    s = narrative_stats(st, gd)

    meta = ("분석 기준일 <strong>%s</strong> · 기준 커밋 <code>%s</code>%s · "
            "기술 %d종(핵심 %d / 보조 %d / 개발도구 %d) · 파일 %d개 중 %d개 스캔<br>"
            "서술: 채움 %d / <span class=\"badge-guess\">추정</span> %d / "
            "<span class=\"badge-todo\">확인 필요</span> %d" % (
                esc(st.get("generated_at", "")),
                esc(g.get("commit") or "git 아님"),
                " <b>⚠ 커밋 안 된 변경이 있는 상태에서 분석됨</b>" if g.get("dirty") else "",
                c["tech_total"], c["core"], c["support"], c["devtool"],
                c["files_total"], c["files_scanned"],
                s["filled"], s["guessed"], s["empty"]))

    lede = (gd.get("project") or {}).get("purpose") or (
        "이 프로젝트에 적용된 기술과 그 기술이 실제로 쓰인 위치, 요청이 지나가는 흐름, "
        "직접 고치기 위해 알아야 할 것을 한 장에 모았습니다.")

    panels = "\n\n".join([
        panel_overview(st, gd), panel_tech(st, gd), panel_flow(st, gd),
        panel_learn(st, gd), panel_run(st, gd),
    ])

    footer = ("생성: <code>project-stack-guide</code> — 프로젝트 기술 복기 &amp; 학습 가이드 "
              '(<a href="https://github.com/seamoon23/project-stack-guide">저장소</a>)<br>'
              "버전·경로는 분석 시점의 파일에서 읽은 값입니다. 코드가 바뀌면 "
              "<code>/project-stack-guide update</code> 로 다시 생성하세요 — "
              "어긋난 곳만 확인하려면 <code>/project-stack-guide audit</code>.")

    out = (tpl.replace("{{TITLE}}", "%s — 기술·학습 가이드" % proj)
              .replace("{{EYEBROW}}", "project-stack-guide")
              .replace("{{LEDE}}", esc(lede))
              .replace("{{META}}", meta)
              .replace("{{PANELS}}", panels)
              .replace("{{FOOTER}}", footer)
              .replace("{{STORE}}", "stackguide-" + slug(st.get("root") or "p")))
    return out, s


def main(argv=None):
    ap = argparse.ArgumentParser(description="stack.json + guide.json → 탭형 HTML")
    ap.add_argument("--stack", required=True)
    ap.add_argument("--guide")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    st = json.loads(Path(a.stack).read_text(encoding="utf-8"))
    gd = {}
    if a.guide and Path(a.guide).is_file():
        gd = json.loads(Path(a.guide).read_text(encoding="utf-8"))
    html_text, s = build(st, gd)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_text, encoding="utf-8")
    print("생성 → %s (%.1f KB)" % (out, len(html_text.encode("utf-8")) / 1024))
    print("서술: 채움 %d / 추정 %d / 비움 %d · 흐름 %d · 개념 %d · 실습 %d"
          % (s["filled"], s["guessed"], s["empty"], s["flows"], s["concepts"], s["exercises"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
