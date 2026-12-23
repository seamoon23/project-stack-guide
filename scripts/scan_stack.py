#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매니페스트·설정·소스를 스캔해 '확인된 사실'만 stack.json 으로 뽑는다.

원칙 (SKILL.md '사실과 추정' 절과 일치해야 함):
  - 파일에서 읽은 것만 기록한다. 추론·판단은 하지 않는다.
  - 락파일이 있으면 락파일 버전이 우선. 확정 못 하면 range=True 로 남긴다.
  - .env 는 키 이름만. 값은 어떤 경우에도 담지 않는다.

단독 실행:
  python scan_stack.py --root <프로젝트루트> [--out stack.json]
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import java_packages

# ── 스캔 제외 ────────────────────────────────────────────────────────────────
SKIP_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", "out", "target", ".next", ".nuxt", ".svelte-kit",
    "coverage", ".pytest_cache", ".mypy_cache", ".idea", ".vscode",
    "vendor", "bower_components", ".gradle", ".terraform", "works", "dev",
}
SOURCE_EXT = {
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".py": "Python", ".java": "Java", ".kt": "Kotlin", ".go": "Go", ".rs": "Rust",
    ".php": "PHP", ".rb": "Ruby", ".cs": "C#", ".vue": "Vue", ".svelte": "Svelte",
    ".jsp": "JSP", ".sql": "SQL", ".css": "CSS", ".scss": "CSS", ".html": "HTML",
    ".xml": "XML", ".sh": "Shell", ".ps1": "PowerShell",
}
MAX_FILE_BYTES = 2_000_000   # 이보다 큰 파일은 import 스캔에서 제외 (생성물·번들 방어)

# 분류 초안 — 최종 판정은 사용자가 한다 (SKILL.md 절차 1)
DEV_HINTS = (
    "eslint", "prettier", "typescript", "vitest", "jest", "playwright", "cypress",
    "webpack", "rollup", "babel", "postcss", "autoprefixer", "nodemon", "ts-node",
    "pytest", "mypy", "ruff", "flake8", "black", "isort", "tox",
    "junit", "mockito", "surefire", "assertj", "testcontainers",
    "@types/", "types-", "-dev", "devtools", "storybook", "husky", "lint-staged",
)
CORE_HINTS = (
    "react", "next", "vue", "nuxt", "svelte", "angular", "express", "fastify", "nest",
    "django", "flask", "fastapi", "spring", "spring-boot", "egovframework",
    "supabase", "firebase", "prisma", "drizzle", "mongoose", "sequelize", "typeorm",
    "mybatis", "hibernate", "sqlalchemy", "gin", "echo", "actix", "axum", "laravel",
)


def read_text(path):
    """인코딩이 섞인 레거시 저장소도 죽지 않게 읽는다."""
    for enc in ("utf-8-sig", "utf-8", "cp949", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
        except OSError:
            return ""
    return ""


def walk_files(root, exclude=()):
    """SKIP_DIRS 와 exclude(상대경로 접두어)를 제외한 전체 파일을 (Path, rel) 로 돌려준다.

    exclude 에는 이 스킬 자신의 산출물 경로가 들어온다. 넣지 않으면 생성한 HTML 이
    다음 스캔에 포함되어 파일 수가 매번 달라지고 '변경 없음' 판정이 성립하지 않는다.
    """
    ex = tuple(e.strip("/") for e in exclude if e)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".git")]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                rel = p.relative_to(root).as_posix()
            except ValueError:
                continue
            if any(rel == e or rel.startswith(e + "/") for e in ex):
                continue
            out.append((p, rel))
    return out


# ── 생태계별 매니페스트 파서 ─────────────────────────────────────────────────
# 각 파서는 {패키지명: {"version": str, "range": bool, "scope": "runtime|dev", "source": rel}} 반환

def parse_package_json(path, rel):
    deps = {}
    try:
        data = json.loads(read_text(path) or "{}")
    except json.JSONDecodeError:
        return deps, {}
    for key, scope in (("dependencies", "runtime"), ("devDependencies", "dev"),
                       ("peerDependencies", "runtime"), ("optionalDependencies", "runtime")):
        for name, spec in (data.get(key) or {}).items():
            spec = str(spec)
            exact = bool(re.fullmatch(r"\d+\.\d+(\.\d+)?([-+].+)?", spec))
            deps[name] = {"version": spec, "range": not exact, "scope": scope, "source": rel}
    meta = {"name": data.get("name"), "scripts": data.get("scripts") or {},
            "packageManager": data.get("packageManager")}
    return deps, meta


def apply_npm_lock(root, deps):
    """락파일에서 실제 설치 버전을 찾아 확정한다. 반환: 사용한 락파일 rel 목록."""
    used = []
    p = root / "package-lock.json"
    if p.is_file():
        try:
            data = json.loads(read_text(p) or "{}")
        except json.JSONDecodeError:
            data = {}
        resolved = {}
        for key, node in (data.get("packages") or {}).items():   # lockfileVersion 2/3
            if key.startswith("node_modules/") and isinstance(node, dict) and node.get("version"):
                resolved[key[len("node_modules/"):]] = node["version"]
        for name, node in (data.get("dependencies") or {}).items():   # v1
            if isinstance(node, dict) and node.get("version"):
                resolved.setdefault(name, node["version"])
        if resolved:
            used.append("package-lock.json")
            for name, ver in resolved.items():
                if name in deps:
                    deps[name].update(version=ver, range=False, locked_by="package-lock.json")
    # pnpm-lock.yaml / yarn.lock — 전체 YAML 파싱 없이 "이름@버전" 패턴만 취한다
    for lock, pat in (
        ("pnpm-lock.yaml", r"^\s{2,}/?(@?[\w.\-/]+?)[@/](\d+\.\d+\.\d+[\w.\-]*)"),
        ("yarn.lock", r'^"?(@?[\w.\-/]+?)@[^\n:]*:\s*\n(?:.*\n)*?\s+version:?\s+"?(\d+\.\d+\.\d+[\w.\-]*)"?'),
    ):
        lp = root / lock
        if not lp.is_file():
            continue
        found = False
        for m in re.finditer(pat, read_text(lp), re.MULTILINE):
            name, ver = m.group(1), m.group(2)
            if name in deps and deps[name].get("range"):
                deps[name].update(version=ver, range=False, locked_by=lock)
                found = True
        if found:
            used.append(lock)
    return used


def parse_requirements(path, rel):
    deps = {}
    for line in (read_text(path) or "").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9._\-\[\]]+)\s*(==|>=|<=|~=|>|<)?\s*([\w.*\-]+)?", line)
        if not m:
            continue
        name = m.group(1).split("[")[0]
        op, ver = m.group(2), m.group(3)
        scope = "dev" if re.search(r"(dev|test)", rel, re.I) else "runtime"
        deps[name] = {"version": ver or "미지정", "range": op != "==", "scope": scope, "source": rel}
    return deps


def parse_pyproject(path, rel):
    """[project].dependencies·[tool.poetry.dependencies] 를 정규식으로 훑는다(tomllib 없이도 동작)."""
    deps = {}
    text = read_text(path) or ""
    for m in re.finditer(r'"([A-Za-z0-9._\-]+)\s*(?:[=<>~!]=?\s*([\w.*\-]+))?"', text):
        name, ver = m.group(1), m.group(2)
        if name.lower() == "python" or "/" in name:
            continue
        deps.setdefault(name, {"version": ver or "미지정", "range": ver is None,
                               "scope": "runtime", "source": rel})
    for m in re.finditer(r'^\s*([A-Za-z0-9._\-]+)\s*=\s*"\^?~?([\w.*\-]+)"', text, re.MULTILINE):
        name, ver = m.group(1), m.group(2)
        if name.lower() in ("python", "name", "version", "description", "readme", "requires-python"):
            continue
        deps.setdefault(name, {"version": ver, "range": True, "scope": "runtime", "source": rel})
    return deps


def parse_pom(path, rel):
    """pom.xml — ${property} 치환 포함. 네임스페이스 무시하고 태그명만 본다."""
    deps = {}
    text = read_text(path) or ""
    pm = re.search(r"<properties>(.*?)</properties>", text, re.S)
    props = dict(re.findall(r"<([\w.\-]+)>([^<>${}]+)</\1>", pm.group(1))) if pm else {}
    for block in re.findall(r"<dependency>(.*?)</dependency>", text, re.S):
        aid = re.search(r"<artifactId>\s*([^<]+?)\s*</artifactId>", block)
        if not aid:
            continue
        gid = re.search(r"<groupId>\s*([^<]+?)\s*</groupId>", block)
        ver = re.search(r"<version>\s*([^<]+?)\s*</version>", block)
        scp = re.search(r"<scope>\s*([^<]+?)\s*</scope>", block)
        v = ver.group(1) if ver else "상속"          # dependencyManagement 로 상속되는 경우
        is_range = ver is None
        ref = re.fullmatch(r"\$\{([^}]+)\}", v)
        if ref:
            key = ref.group(1)
            v = props.get(key, v)
            is_range = key not in props
        scope = "dev" if (scp and scp.group(1) in ("test", "provided")) else "runtime"
        deps[aid.group(1)] = {"version": v, "range": is_range, "scope": scope, "source": rel,
                              "group": gid.group(1) if gid else None}
    return deps


def parse_gradle(path, rel):
    deps = {}
    pat = (r"(implementation|api|compileOnly|runtimeOnly|testImplementation|testCompile|"
           r"annotationProcessor)\s*\(?\s*['\"]([^'\"]+)['\"]")
    for m in re.finditer(pat, read_text(path) or ""):
        conf, coord = m.group(1), m.group(2)
        parts = coord.split(":")
        if len(parts) < 2:
            continue
        scope = "dev" if conf.startswith("test") or conf == "annotationProcessor" else "runtime"
        deps[parts[1]] = {"version": parts[2] if len(parts) > 2 else "미지정",
                          "range": len(parts) <= 2, "scope": scope,
                          "source": rel, "group": parts[0]}
    return deps


def parse_go_mod(path, rel):
    deps = {}
    block = False
    for line in (read_text(path) or "").splitlines():
        s = line.strip()
        if s.startswith("require ("):
            block = True
            continue
        if block and s == ")":
            block = False
            continue
        m = re.match(r"(?:require\s+)?([\w.\-]+(?:\.[\w.\-]+)*/[^\s]+)\s+(v[\w.\-+]+)", s)
        if m and (block or s.startswith("require ")):
            deps[m.group(1)] = {"version": m.group(2), "range": False,
                                "scope": "runtime", "source": rel}
    return deps


def parse_cargo(path, rel):
    deps, section = {}, None
    for line in (read_text(path) or "").splitlines():
        s = line.strip()
        if s.startswith("["):
            section = s.strip("[]")
            continue
        if section and "dependencies" in section:
            m = re.match(r'([\w\-]+)\s*=\s*(?:"([^"]+)"|\{[^}]*version\s*=\s*"([^"]+)")', s)
            if m:
                ver = m.group(2) or m.group(3) or "미지정"
                deps[m.group(1)] = {"version": ver,
                                    "range": not re.fullmatch(r"\d+\.\d+\.\d+", ver),
                                    "scope": "dev" if "dev-" in section else "runtime",
                                    "source": rel}
    return deps


def parse_composer(path, rel):
    deps = {}
    try:
        data = json.loads(read_text(path) or "{}")
    except json.JSONDecodeError:
        return deps
    for key, scope in (("require", "runtime"), ("require-dev", "dev")):
        for name, spec in (data.get(key) or {}).items():
            spec = str(spec)
            deps[name] = {"version": spec, "range": not re.fullmatch(r"\d+\.\d+(\.\d+)?", spec),
                          "scope": scope, "source": rel}
    return deps


# ── 사용처 추적 ─────────────────────────────────────────────────────────────
IMPORT_PATTERNS = [
    r"""import\s+(?:[\w*\s{},$]+\s+from\s+)?['"]([^'"./][^'"]*)['"]""",   # JS/TS import
    r"""require\(\s*['"]([^'"./][^'"]*)['"]\s*\)""",                       # CJS require
    r"""from\s+['"]([^'"./][^'"]*)['"]""",                                 # dynamic/re-export
    r"""^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))""",             # Python
    r"""^\s*import\s+((?:[a-z]\w*\.){2,}[\w*]+)\s*;""",                    # Java
    r'''^\s*use\s+([\w:]+)''',                                             # Rust/PHP
]


def usage_key(mod):
    """import 문자열을 패키지 이름 후보로 정규화한다. @scope/pkg 는 두 조각까지 유지."""
    mod = mod.strip()
    if mod.startswith("@"):
        return "/".join(mod.split("/")[:2])
    return mod.split("/")[0].split(".")[0]


JAVA_SOURCE_EXT = (".java", ".kt", ".jsp", ".jspf", ".tag")
JAVA_CONFIG_EXT = (".xml", ".properties", ".yml", ".yaml")
JAVA_IMPORT = re.compile(r"^[ \t]*import\s+(?:static\s+)?([\w.]+)", re.MULTILINE)
JAVA_CLASS = re.compile(r"\b[a-z]\w*(?:\.[a-z_]\w*)*\.[A-Z]\w*(?:\.\w+)*")   # 패키지까지 적은 클래스
JAVA_COMMENT_LINE = re.compile(r"^[ \t]*(?://|/?\*).*$", re.MULTILINE)
JSP_COMMENT = re.compile(r"<%--.*?--%>", re.DOTALL)
JSP_IMPORT = re.compile(r"""<%@\s*page\b[^%]*?\bimport\s*=\s*["']([^"']+)""")
JSP_TAGLIB = re.compile(r"""\buri\s*=\s*["']([^"']+)""")
XML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
XML_LOGGER = re.compile(r"<(?:logger|asynclogger|category)\b[^>]*>", re.IGNORECASE)
XML_NS = re.compile(r"""\bxmlns(?::([\w-]+))?\s*=\s*["']([^"']+)""")
JDBC_URL = re.compile(r"\bjdbc:(?:(log4jdbc):)?(\w+):")


def java_refs(name, ext, text):
    """파일 하나가 가리키는 Java 패키지 접두어(java_packages 표 기준).

    주석과 로거 이름은 사용이 아니므로 뺀다. 빌드 파일은 선언이지 사용처가 아니다.
    """
    if ext == ".xml":
        if name == "pom.xml" or "http://maven.apache.org/POM/" in text:
            return set()
        text = XML_LOGGER.sub("", XML_COMMENT.sub("", text))
    elif ext in JAVA_CONFIG_EXT:
        text = re.sub(r"^[ \t]*[#!].*$", "", text, flags=re.MULTILINE)
    else:
        text = JAVA_COMMENT_LINE.sub("", JSP_COMMENT.sub("", text))

    refs = set()
    names = set(JAVA_CLASS.findall(text))
    if ext in JAVA_SOURCE_EXT:
        names.update(JAVA_IMPORT.findall(text))
    if ext in (".jsp", ".jspf", ".tag"):
        for group in JSP_IMPORT.findall(text):
            names.update(n.strip().rstrip("*") for n in group.split(","))
        for uri in JSP_TAGLIB.findall(text):
            for head, prefixes in java_packages.TAGLIB_URIS:
                if uri.startswith(head):
                    refs.update(prefixes)
    if ext == ".xml":
        for ns, uri in XML_NS.findall(text):
            if not ns or "<%s:" % ns in text:       # 선언만 하고 안 쓰는 네임스페이스 제외
                refs.update(java_packages.XML_NAMESPACES.get(uri, ()))
        refs.update(p for mark, p in java_packages.XML_DOCTYPES if mark in text)
    for wrapper, vendor in JDBC_URL.findall(text):
        names.update(java_packages.JDBC_URLS.get(v, "") for v in (wrapper, vendor))
    names.add(java_packages.CONFIG_NAMES.get(name, ""))
    refs.update(java_packages.owner_prefix(n.strip(".")) for n in names if n)
    refs.update(p for head, p in java_packages.WRAPPERS if any(n.startswith(head) for n in names))
    refs.discard(None)
    return refs


def scan_usage(files, deps):
    """의존성별 사용 파일. 확인된 사실만 남긴다.

    반환: (소스에서 쓰는 파일, 설정에서 가리키는 파일, 언어별 파일 수, 스캔한 파일 수)
    Java 의존성은 이름이 패키지와 달라 java_packages 표로 따로 센다.
    """
    java = {}                                      # 패키지 접두어 → 의존성 이름들
    index = {}                                     # 정규화 키 → 의존성 이름들 (Java 외)
    for name, info in deps.items():
        if info.get("ecosystem") == "java":
            for prefix in java_packages.packages_of(info.get("group"), name) or ():
                java.setdefault(prefix, set()).add(name)
        else:
            index.setdefault(usage_key(name).lower(), set()).add(name)
    usage = {name: [] for name in deps}
    config_usage = {name: [] for name in deps}
    lang_count = {}
    scanned = 0
    for path, rel in files:
        ext = path.suffix.lower()
        lang = SOURCE_EXT.get(ext)
        is_java = bool(java) and ext in JAVA_SOURCE_EXT + JAVA_CONFIG_EXT
        if lang:
            lang_count[lang] = lang_count.get(lang, 0) + 1
        elif not is_java:
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        text = read_text(path)
        if not text:
            continue
        if is_java:
            found = config_usage if ext in JAVA_CONFIG_EXT else usage
            for name in {n for p in java_refs(path.name, ext, text) for n in java.get(p, ())}:
                found[name].append(rel)
        if not lang:
            continue
        scanned += 1
        hits = set()
        for pat in IMPORT_PATTERNS:
            for m in re.finditer(pat, text, re.MULTILINE):
                mod = next((g for g in m.groups() if g), None)
                if mod:
                    hits.add(usage_key(mod).lower())
        for key in hits:
            for name in index.get(key, ()):
                if rel not in usage[name]:
                    usage[name].append(rel)
    return usage, config_usage, lang_count, scanned


def java_usage(name, info, used, in_config):
    """Java 의존성의 사용 구분. '확인 필요'를 '선언만'으로 단정하지 않는다."""
    if java_packages.packages_of(info.get("group"), name) is None:
        return "unknown"
    return "code" if used else "config" if in_config else "declared"


ENV_FILES = (".env.example", ".env.sample", ".env.template", ".env.local.example")


def scan_env_keys(root, files):
    """환경변수 '키 이름'만 모은다. 값은 절대 담지 않는다 (안전 원칙 4)."""
    keys = {}
    for path, rel in files:
        name = path.name
        is_env_example = name in ENV_FILES
        if is_env_example:
            for line in (read_text(path) or "").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k = line.split("=", 1)[0].strip()
                if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
                    keys.setdefault(k, {"key": k, "declared_in": [], "used_in": []})
                    if rel not in keys[k]["declared_in"]:
                        keys[k]["declared_in"].append(rel)
        elif path.suffix.lower() in SOURCE_EXT and name != ".env":
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            text = read_text(path)
            for m in re.finditer(r"(?:process\.env\.|process\.env\[['\"]|os\.environ(?:\.get)?[\[(]['\"]|"
                                 r"import\.meta\.env\.|System\.getenv\(\s*[\"'])([A-Za-z_][A-Za-z0-9_]*)",
                                 text):
                k = m.group(1)
                keys.setdefault(k, {"key": k, "declared_in": [], "used_in": []})
                if rel not in keys[k]["used_in"]:
                    keys[k]["used_in"].append(rel)
    return sorted(keys.values(), key=lambda d: d["key"])


# ── 분류·기타 사실 ──────────────────────────────────────────────────────────

def classify(name, info, usage_count):
    """핵심/보조/개발도구 초안. 최종 판정은 사용자가 한다 (SKILL.md 절차 1)."""
    low = name.lower()
    if info.get("scope") == "dev" or any(h in low for h in DEV_HINTS):
        return "개발도구"
    if any(h in low for h in CORE_HINTS):
        return "핵심"
    return "보조"


CONFIG_FILES = (
    "tsconfig.json", "jsconfig.json", "next.config.js", "next.config.mjs", "next.config.ts",
    "vite.config.js", "vite.config.ts", "tailwind.config.js", "tailwind.config.ts",
    "postcss.config.js", "eslint.config.js", ".eslintrc.json", ".eslintrc.js",
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml", "Makefile",
    "vercel.json", "netlify.toml", "nginx.conf", "web.xml", "application.yml",
    "application.properties", "settings.gradle", "settings.gradle.kts",
)


def scan_configs(files):
    out = []
    for path, rel in files:
        if path.name in CONFIG_FILES or rel.startswith(".github/workflows/"):
            out.append(rel)
    return sorted(out)


def git_facts(root):
    """기준 커밋·작업트리 청결도. git 저장소가 아니면 빈 값."""
    def run(args):
        try:
            r = subprocess.run(["git"] + args, cwd=str(root), stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=15)
            return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""
    commit = run(["rev-parse", "--short", "HEAD"])
    if not commit:
        return {"commit": "", "branch": "", "dirty": None, "subject": ""}
    return {
        "commit": commit,
        "branch": run(["rev-parse", "--abbrev-ref", "HEAD"]),
        "dirty": bool(run(["status", "--porcelain"])),
        "subject": run(["log", "-1", "--pretty=%s"]),
    }


def dir_tree(root, files, max_depth=2, max_entries=40):
    """상위 디렉터리 구조 (파일 수 포함). 추측 없이 실제 개수만."""
    counts = {}
    for _, rel in files:
        parts = rel.split("/")
        for depth in range(1, min(max_depth, len(parts)) + 1):
            if depth == len(parts):
                key = "/".join(parts[:-1]) or "."
            else:
                key = "/".join(parts[:depth])
            counts[key] = counts.get(key, 0) + 1
    items = [{"path": k, "files": v} for k, v in counts.items() if k != "."]
    items.sort(key=lambda d: (-d["files"], d["path"]))
    return items[:max_entries]


# ── 메인 ────────────────────────────────────────────────────────────────────
MANIFESTS = (
    ("package.json", "node"), ("requirements.txt", "python"), ("requirements-dev.txt", "python"),
    ("pyproject.toml", "python"), ("pom.xml", "java"), ("build.gradle", "java"),
    ("build.gradle.kts", "java"), ("go.mod", "go"), ("Cargo.toml", "rust"),
    ("composer.json", "php"),
)


def scan(root, exclude=()):
    root = Path(root).resolve()
    if not root.is_dir():
        raise SystemExit("오류: 경로를 찾을 수 없습니다 — %s" % root)

    files = walk_files(root, exclude)
    rel_set = {rel for _, rel in files}

    deps, manifests, meta, locks = {}, [], {}, []
    for fname, eco in MANIFESTS:
        # 루트 + 1단계 하위(모노레포 대비하되 카드가 섞이지 않게 루트 우선)
        for path, rel in files:
            if path.name != fname or rel.count("/") > 1:
                continue
            manifests.append({"file": rel, "ecosystem": eco})
            if fname == "package.json":
                d, m = parse_package_json(path, rel)
                if rel == "package.json":
                    meta.update({k: v for k, v in m.items() if v})
            elif fname in ("requirements.txt", "requirements-dev.txt"):
                d = parse_requirements(path, rel)
            elif fname == "pyproject.toml":
                d = parse_pyproject(path, rel)
            elif fname == "pom.xml":
                d = parse_pom(path, rel)
            elif fname.startswith("build.gradle"):
                d = parse_gradle(path, rel)
            elif fname == "go.mod":
                d = parse_go_mod(path, rel)
            elif fname == "Cargo.toml":
                d = parse_cargo(path, rel)
            else:
                d = parse_composer(path, rel)
            for name, info in d.items():
                info["ecosystem"] = eco
                deps.setdefault(name, info)

    locks = apply_npm_lock(root, deps)

    usage, config_usage, lang_count, scanned = scan_usage(files, deps)
    env_keys = scan_env_keys(root, files)

    techs = []
    for name, info in sorted(deps.items(), key=lambda kv: kv[0].lower()):
        used = sorted(usage.get(name, []))
        techs.append({
            "name": name,
            "version": info.get("version", "미지정"),
            "version_is_range": bool(info.get("range")),
            "locked_by": info.get("locked_by"),
            "scope": info.get("scope", "runtime"),
            "ecosystem": info.get("ecosystem", ""),
            "group": info.get("group"),
            "source": info.get("source", ""),
            "category": classify(name, info, len(used)),
            "used_in": used[:40],
            "used_in_count": len(used),
        })
        if info.get("ecosystem") == "java":
            in_config = sorted(config_usage.get(name, []))
            techs[-1].update(usage=java_usage(name, info, used, in_config),
                             config_in=in_config[:40], config_in_count=len(in_config))

    unused = [t["name"] for t in techs if t["used_in_count"] == 0 and t["scope"] == "runtime"
              and t.get("usage", "declared") == "declared"]
    unknown = [t["name"] for t in techs if t.get("usage") == "unknown"]

    data = {
        "schema": 1,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "root": root.name,
        "project_name": meta.get("name") or root.name,
        "git": git_facts(root),
        "counts": {
            "tech_total": len(techs),
            "core": sum(1 for t in techs if t["category"] == "핵심"),
            "support": sum(1 for t in techs if t["category"] == "보조"),
            "devtool": sum(1 for t in techs if t["category"] == "개발도구"),
            "files_total": len(files),
            "files_scanned": scanned,
        },
        "languages": [{"name": k, "files": v}
                      for k, v in sorted(lang_count.items(), key=lambda kv: -kv[1])],
        "manifests": manifests,
        "lockfiles": locks,
        "scripts": meta.get("scripts") or {},
        "package_manager": meta.get("packageManager"),
        "configs": scan_configs(files),
        "env_keys": env_keys,
        "tree": dir_tree(root, files),
        "technologies": techs,
        "unused_candidates": unused,
        "file_index": sorted(rel_set),
    }
    if unknown:
        data["usage_unknown"] = unknown
    return data


def usage_label(t):
    """표의 '사용파일' 칸."""
    if t.get("usage") == "unknown":
        return "확인 필요"
    if t.get("usage") == "config":
        return "0 (설정 %d)" % t["config_in_count"]
    return "%d" % t["used_in_count"]


def print_table(data):
    """scan 모드 보고용 표 — 실측값만 출력."""
    c = data["counts"]
    g = data["git"]
    print("프로젝트: %s" % data["project_name"])
    print("기준: %s · 커밋 %s%s" % (
        data["generated_at"], g["commit"] or "(git 아님)",
        " ⚠커밋 안 된 변경 있음" if g.get("dirty") else ""))
    print("기술 %d종 (핵심 %d / 보조 %d / 개발도구 %d) · 파일 %d개 중 %d개 스캔"
          % (c["tech_total"], c["core"], c["support"], c["devtool"],
             c["files_total"], c["files_scanned"]))
    print("매니페스트: %s" % (", ".join(m["file"] for m in data["manifests"]) or "없음"))
    print("락파일: %s" % (", ".join(data["lockfiles"]) or "없음 (버전이 범위로 남음)"))
    print("")
    print("%-32s %-14s %-8s %-24s %s" % ("기술", "버전", "분류", "출처", "사용파일"))
    print("-" * 100)
    for t in data["technologies"]:
        ver = t["version"] + (" (범위)" if t["version_is_range"] else "")
        print("%-32s %-14s %-8s %-24s %s" % (t["name"][:32], ver[:14], t["category"],
                                             t["source"][:24], usage_label(t)))
    if data["unused_candidates"]:
        print("\n미사용 후보(런타임 의존인데 import 0건): %s"
              % ", ".join(data["unused_candidates"]))
        if any("usage" in t for t in data["technologies"]):
            print("  (Java 는 소스·설정에서 참조 0건. 다른 라이브러리가 대신 부를 수 있으니 지우기 전에 확인)")
    if data.get("usage_unknown"):
        print("\n확인 필요(패키지를 확정할 수 없어 사용처를 세지 않음): %s"
              % ", ".join(data["usage_unknown"]))
    if data["env_keys"]:
        print("환경변수 키 %d개 (값은 수집하지 않음): %s"
              % (len(data["env_keys"]), ", ".join(k["key"] for k in data["env_keys"][:12])))


def setup_output():
    """한글 Windows(cp949)에서 '—' 같은 문자를 출력하다 멈추지 않게 한다."""
    for stream in (sys.stdout, sys.stderr):
        try:                            # 파이프면 UTF-8, 콘솔이면 콘솔 인코딩을 유지
            stream.reconfigure(**({"errors": "replace"} if stream.isatty()
                                  else {"encoding": "utf-8", "errors": "replace"}))
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="프로젝트 기술 스캔 (사실만 추출)")
    ap.add_argument("--root", required=True, help="프로젝트 루트")
    ap.add_argument("--out", help="stack.json 출력 경로 (없으면 표만 출력)")
    ap.add_argument("--exclude", action="append", default=[],
                    help="스캔에서 제외할 상대경로 (여러 번 지정 가능)")
    a = ap.parse_args(argv)
    data = scan(a.root, a.exclude)
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("stack.json 저장 → %s" % out)
    print_table(data)
    return 0


if __name__ == "__main__":
    setup_output()
    sys.exit(main())
