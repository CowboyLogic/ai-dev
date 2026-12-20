#!/usr/bin/env python3
"""Fetch a client-config skill's upstream sources and track what has been reconciled.

The canonical copy is ``scripts/update_references.py`` in CowboyLogic/ai-dev. Each
``skills/client-config-*/scripts/update-references.py`` is a byte-identical copy of it, so
edit the canonical file and copy it over. Standard library only, Python 3.10 or later.

Commands (the manifest is ``sources.json`` in the skill folder):

    update-references.py fetch [--ref references/<file>.md]
    update-references.py release-notes --line <name> --from <version> --to <version>
    update-references.py reconcile (--url <url>... | --ref references/<file>.md...)
    update-references.py report [--format pr-table]

``fetch`` stages every source and writes a coverage report. It records only what was
fetched. Reconciliation is recorded for each mapping of a source, to a reference file or to
the index: a mapping stays unreconciled until ``reconcile`` says it has been checked against
the fetched body and the reference's current ``covers`` text. A fetch with any failed URL
keeps nothing and records nothing.

``report --format pr-table`` prints one row per source for a refresh PR: what the last
fetch got and which of it is reconciled, then whether coverage is complete.

``release-notes`` stages the raw notes of every stable version after ``--from`` up to and
including ``--to``. Every line is checked against its ``inventory`` of published releases
(npm, a repository's tags, or a JSON list of releases), so a release missing from the
changelog or from GitHub's release list fails the window. A JSON list holds only recent
releases, so it must list ``--from`` as well as ``--to``. It fails rather than falling back
to a summary.

Set ``GITHUB_TOKEN`` to raise the GitHub API rate limit. Exit codes: 0 success, 1 a fetch
or reconcile failure, 2 a usage or manifest error.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath

SCHEMA_VERSION = 1
MANIFEST_NAME = "sources.json"

DOCS_HOST = "docs.github.com"
DOCS_ARTICLE_API = "https://docs.github.com/api/article/body?pathname="
GITHUB_API = "https://api.github.com"
# GitHub times out (HTTP 504) on 100 releases of a repository with many assets.
PER_PAGE = 30
TAGS_PER_PAGE = 100
NPM_REGISTRY = "https://registry.npmjs.org"
NPM_TYPES = ("application/vnd.npm.install-v1+json", "application/json")
INVENTORY_KEYS = {
    "npm": ("package",),
    "github-tags": ("repo", "tag_prefix"),
    "json-list": ("url", "list", "field", "tag_prefix"),
}
TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (compatible; client-config-updater/1.0)"

DOC_TYPES = ("text/markdown", "text/x-markdown", "text/plain", "application/json")
HTML_TYPES = ("text/html",)
STATUSES = ("failed", "new", "changed", "unchanged")
INDEX_KEY = "index"


class ManifestError(Exception):
    """A usage or manifest problem: exit code 2."""


class FetchError(Exception):
    """A source could not be fetched or used: exit code 1."""


# -- HTTP ---------------------------------------------------------------------


class _Redirects(urllib.request.HTTPRedirectHandler):
    """Also follow 308, which Python 3.10 does not."""

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(
            req, fp, 307 if code == 308 else code, msg, headers, newurl
        )


def open_url(url: str, headers: dict, secret_headers: dict | None = None) -> tuple[str, str, bytes]:
    """GET a URL and return its final URL, Content-Type and body."""
    request = urllib.request.Request(url, headers=headers)
    for name, value in (secret_headers or {}).items():
        # Unredirected headers are not copied to a redirect target.
        request.add_unredirected_header(name, value)
    with urllib.request.build_opener(_Redirects).open(request, timeout=TIMEOUT) as response:
        return response.geturl(), response.headers.get("Content-Type", ""), response.read()


def redact(text: str) -> str:
    token = os.environ.get("GITHUB_TOKEN")
    return text.replace(token, "***") if token else text


def request(
    url: str, accept: str = "text/markdown", secret_headers: dict | None = None
) -> tuple[str, str, bytes]:
    """``open_url`` with every failure turned into a FetchError naming the host."""
    host = urllib.parse.urlsplit(url).netloc
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    try:
        final_url, content_type, body = open_url(url, headers, secret_headers)
    except urllib.error.HTTPError as error:
        try:
            detail = " ".join(error.read(300).decode("utf-8", errors="replace").split())
        except (OSError, http.client.HTTPException):
            detail = ""
        message = f"HTTP {error.code} {error.reason} from {host} for {url}"
        raise FetchError(redact(f"{message}: {detail}" if detail else message)) from None
    except (OSError, ValueError, http.client.HTTPException) as error:
        reason = getattr(error, "reason", error)
        raise FetchError(redact(f"cannot fetch from {host}: {url}: {reason}")) from None
    return final_url, content_type, body


def media_type(content_type: str) -> str:
    return content_type.split(";")[0].strip().lower()


def require_type(url: str, content_type: str, accepted: tuple[str, ...]) -> str:
    media = media_type(content_type)
    if media not in accepted:
        raise FetchError(
            f"{url}: unacceptable content type {media or '(none)'!r}; "
            f"expected one of {', '.join(accepted)}"
        )
    return media


def decode(url: str, body: bytes) -> str:
    try:
        return body.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise FetchError(f"{url}: body is not UTF-8 ({error})") from None


def to_fetch_url(url: str) -> str:
    """Map a docs.github.com page to the docs article API, which returns Markdown."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.netloc == DOCS_HOST and not parsed.path.startswith("/api/"):
        return DOCS_ARTICLE_API + urllib.parse.quote(parsed.path, safe="/")
    return url


# -- hashing and staging names ------------------------------------------------


def normalize(text: str, is_json: bool = False) -> str:
    """The form a body is hashed in, so that cosmetic differences do not count."""
    if is_json:
        return json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def staged_name(url: str, is_json: bool = False) -> str:
    """A file name unique to the URL: host, path and a short hash of the whole URL."""
    parsed = urllib.parse.urlsplit(url)
    stem = parsed.netloc + parsed.path
    suffix = PurePosixPath(parsed.path).suffix.lower()
    if suffix in (".md", ".json", ".ts", ".txt"):
        stem = stem[: -len(suffix)]
    else:
        suffix = ".json" if is_json else ".md"
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")[:120] or "source"
    return f"{slug}-{digest(url)[:8]}{suffix}"


def staging_dir(skill_root: Path) -> Path:
    """``<repo>/.agent-output/<skill>/_fetched`` in a checkout, else inside the skill."""
    for folder in (skill_root, *skill_root.parents):
        if (folder / ".git").exists():
            return folder / ".agent-output" / skill_root.name / "_fetched"
    return skill_root / "_fetched"


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


# -- manifest -----------------------------------------------------------------


def _is_web_url(value: object) -> bool:
    return isinstance(value, str) and value.startswith(("https://", "http://"))


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ManifestError(f"no manifest at {path}") from None
    except (OSError, ValueError) as error:
        raise ManifestError(f"cannot read {path}: {error}") from None

    def need(ok: bool, message: str) -> None:
        if not ok:
            raise ManifestError(f"{path}: {message}")

    need(isinstance(data, dict), "top level must be an object")
    need(
        data.get("schema_version") == SCHEMA_VERSION,
        f"schema_version must be {SCHEMA_VERSION}",
    )
    need(_is_web_url(data.get("index")), "index must be an http(s) URL")
    for key in ("release_notes", "references", "authored"):
        need(isinstance(data.get(key), dict), f"{key} must be an object")
    for name, entry in data["references"].items():
        need(isinstance(entry, dict), f"references[{name!r}] must be an object")
        need(isinstance(entry.get("covers"), str), f"references[{name!r}].covers must be text")
        urls = entry.get("urls")
        need(
            isinstance(urls, list) and bool(urls) and all(_is_web_url(u) for u in urls),
            f"references[{name!r}].urls must be a non-empty list of http(s) URLs",
        )
    state = data.get("state", {})
    need(isinstance(state, dict), "state must be an object")
    for url, entry in state.items():
        need(isinstance(entry, dict), f"state[{url!r}] must be an object")
        need(set(entry) <= {"fetched", "reconciled"}, f"state[{url!r}] has unknown keys")
        reconciled = entry.get("reconciled", {})
        need(isinstance(reconciled, dict), f"state[{url!r}].reconciled must be an object")
        records = [("fetched", entry["fetched"])] if "fetched" in entry else []
        records += [(f"reconciled[{key!r}]", record) for key, record in reconciled.items()]
        for where, record in records:
            need(
                isinstance(record, dict) and isinstance(record.get("sha256"), str),
                f"state[{url!r}].{where} is not a record with a sha256",
            )
    return data


def save_manifest(path: Path, data: dict) -> None:
    if "state" in data:
        data["state"] = dict(sorted(data["state"].items()))
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        shutil.copymode(path, temporary)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def references_by_url(manifest: dict) -> dict[str, list[str]]:
    """Every source URL, index first, with the reference files it feeds."""
    urls: dict[str, list[str]] = {manifest["index"]: []}
    for name, entry in manifest["references"].items():
        for url in entry["urls"]:
            feeds = urls.setdefault(url, [])
            if name not in feeds:
                feeds.append(name)
    return urls


def mappings_of(manifest: dict, url: str, feeds: list[str]) -> dict[str, str | None]:
    """A URL's current mappings, each with the hash of the reference's ``covers`` text."""
    mappings: dict[str, str | None] = {INDEX_KEY: None} if url == manifest["index"] else {}
    mappings.update({name: digest(manifest["references"][name]["covers"]) for name in feeds})
    return mappings


# -- coverage -----------------------------------------------------------------


def review_status(
    state: dict, mappings: dict[str, str | None], fetched_sha: str | None = None
) -> tuple[str, list[str]]:
    """A source's status, and the mappings not reconciled with what was fetched."""
    reconciled = state.get("reconciled", {})
    fetched = fetched_sha or state.get("fetched", {}).get("sha256")
    pending = [
        key
        for key, covers in mappings.items()
        if key not in reconciled
        or reconciled[key]["sha256"] != fetched
        or reconciled[key].get("covers_sha256") != covers
    ]
    if not pending:
        return "unchanged", pending
    return ("changed" if any(key in reconciled for key in mappings) else "new"), pending


def hash_change(state: dict, mappings: dict[str, str | None], fetched_sha: str) -> str:
    """Whether the fetched body differs from what was last reconciled, whatever is pending.

    ``fetch`` records this in the run, because ``reconcile`` overwrites the hashes it compares.
    """
    reconciled = state.get("reconciled", {})
    seen = [reconciled[key]["sha256"] for key in mappings if key in reconciled]
    if not seen:
        return "new"
    return "yes" if any(sha != fetched_sha for sha in seen) else "no"


def cell(value: object) -> str:
    return str(value).replace("|", r"\|") if value not in (None, "", []) else "-"


def render_coverage(skill: str, heading: str, rows: list[dict]) -> str:
    lines = [
        f"# Coverage: {skill}",
        "",
        heading,
        "",
        "| URL | Status | Reference files | Staged file | Size (bytes) | Redirected to |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        feeds = list(row["references"])
        if row["index"]:
            feeds.insert(0, "(index)")
        lines.append(
            f"| {cell(row['url'])} | {row['status']} | {cell(', '.join(feeds))} | "
            f"{cell(row['staged'])} | {cell(row['size'])} | {cell(row['final_url'])} |"
        )
    errors = [row for row in rows if row["error"]]
    if errors:
        lines += ["", "## Errors", ""]
        lines += [f"- {row['error']}" for row in errors]
    lines += ["", "## Counts", ""]
    lines += [f"- {name}: {sum(row['status'] == name for row in rows)}" for name in STATUSES]
    lines.append(f"- total: {len(rows)}")
    lines += ["", "## Unreconciled sources", ""]
    unreconciled = [row for row in rows if row["status"] != "unchanged"]
    lines += [
        f"- {row['url']} ({row['status']}): "
        + ", ".join("(index)" if key == INDEX_KEY else key for key in row["unreconciled"])
        for row in unreconciled
    ] or ["None."]
    return "\n".join(lines) + "\n"


# -- fetch --------------------------------------------------------------------


def fetch_source(url: str) -> dict:
    target = to_fetch_url(url)
    final_url, content_type, body = request(target)
    media = require_type(url, content_type, DOC_TYPES)
    text = decode(url, body)
    if not text.strip():
        raise FetchError(f"{url}: empty body")
    is_json = media == "application/json"
    looks_json = is_json or urllib.parse.urlsplit(url).path.endswith(".json")
    try:
        normalized = normalize(text, is_json=looks_json)
    except ValueError as error:
        if is_json:
            raise FetchError(f"{url}: invalid JSON ({error})") from None
        looks_json = False
        normalized = normalize(text)
    return {
        "body": body,
        "is_json": looks_json,
        "sha256": digest(normalized),
        "final_url": final_url if final_url != target else None,
    }


def fetch(manifest_path: Path, staging: Path, ref: str | None) -> int:
    manifest = load_manifest(manifest_path)
    feeds = references_by_url(manifest)
    if ref is None:
        urls = list(feeds)
    elif ref in manifest["references"]:
        urls = list(dict.fromkeys(manifest["references"][ref]["urls"]))
    else:
        raise ManifestError(f"unknown reference: {ref}")

    sources = staging / "sources"
    rows: list[dict] = []
    completed = False
    try:
        if sources.exists():
            shutil.rmtree(sources)
        for name in ("coverage.json", "coverage.md"):
            (staging / name).unlink(missing_ok=True)
        sources.mkdir(parents=True)
        for number, url in enumerate(urls, 1):
            print(f"[{number}/{len(urls)}] {url}", flush=True)
            row = {
                "url": url,
                "references": feeds[url],
                "index": url == manifest["index"],
                "staged": None,
                "size": None,
                "final_url": None,
                "sha256": None,
                "error": None,
            }
            try:
                result = fetch_source(url)
                name = staged_name(url, result["is_json"])
                (sources / name).write_bytes(result["body"])
            except (FetchError, OSError) as error:
                row["error"] = str(error) if isinstance(error, FetchError) else f"{url}: {error}"
                print(f"  FAILED: {row['error']}")
            else:
                row.update(
                    staged=f"sources/{name}",
                    size=len(result["body"]),
                    final_url=result["final_url"],
                    sha256=result["sha256"],
                )
            rows.append(row)

        state = manifest.get("state", {})
        failed = sum(1 for row in rows if row["error"])
        for row in rows:
            mappings = mappings_of(manifest, row["url"], row["references"])
            if row["error"]:
                row["status"], row["unreconciled"] = "failed", list(mappings)
            else:
                row["status"], row["unreconciled"] = review_status(
                    state.get(row["url"], {}), mappings, row["sha256"]
                )
                row["hash"] = hash_change(state.get(row["url"], {}), mappings, row["sha256"])
            if failed:
                row["staged"] = None
        if failed:
            shutil.rmtree(sources)

        scope = ref or "all sources"
        outcome = (
            f"FAILED: {failed} of {len(rows)} URL(s) failed, nothing was kept or recorded"
            if failed
            else f"succeeded: {len(rows)} URL(s)"
        )
        heading = f"Fetch of {scope} on {today()} {outcome}."
        run = {"date": today(), "ref": ref, "ok": not failed, "sources": rows}
        (staging / "coverage.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
        (staging / "coverage.md").write_text(
            render_coverage(manifest_path.resolve().parent.name, heading, rows), encoding="utf-8"
        )

        if not failed:
            state = manifest.setdefault("state", {})
            for row in rows:
                state.setdefault(row["url"], {})["fetched"] = {
                    "sha256": row["sha256"],
                    "on": today(),
                }
            save_manifest(manifest_path, manifest)
        completed = not failed
    finally:
        # A partial set must never be usable, whatever stopped the run.
        if not completed:
            shutil.rmtree(sources, ignore_errors=True)

    counts = ", ".join(f"{sum(r['status'] == s for r in rows)} {s}" for s in STATUSES)
    print(f"\n{heading}\n{counts}\nCoverage report: {staging / 'coverage.md'}")
    return 1 if failed else 0


# -- reconcile and report -----------------------------------------------------


def reconcile(manifest_path: Path, urls: list[str] | None, refs: list[str] | None) -> int:
    manifest = load_manifest(manifest_path)
    if refs:
        unknown_refs = [ref for ref in refs if ref not in manifest["references"]]
        if unknown_refs:
            raise ManifestError(f"unknown reference: {', '.join(unknown_refs)}")
        urls = [url for ref in refs for url in manifest["references"][ref]["urls"]]
    urls = list(dict.fromkeys(urls or []))
    known = references_by_url(manifest)
    state = manifest.get("state", {})
    problems = []
    for url in urls:
        if url not in known:
            problems.append(f"unknown URL: {url}")
        elif "fetched" not in state.get(url, {}):
            problems.append(f"no successful fetch recorded, run fetch first: {url}")
    if problems:
        print("\n".join(f"ERROR: {problem}" for problem in problems))
        print("nothing was reconciled")
        return 1
    for url in urls:
        mappings = mappings_of(manifest, url, known[url])
        # --ref accepts only the named references' mappings, never a shared URL's others.
        accepted = [key for key in mappings if not refs or key in refs]
        records = state[url].setdefault("reconciled", {})
        for key in accepted:
            record = {"sha256": state[url]["fetched"]["sha256"], "on": today()}
            if mappings[key] is not None:
                record["covers_sha256"] = mappings[key]
            records[key] = record
        print(f"reconciled: {url} ({', '.join(accepted)})")
    save_manifest(manifest_path, manifest)
    return 0


def render_pr_table(manifest: dict, run: dict, heading: str) -> str:
    """A PR's "Sources checked" table: only what the last fetch got counts as covered."""
    state = manifest.get("state", {})
    last = {row["url"]: row for row in run.get("sources", [])}
    sources = references_by_url(manifest)
    lines = [
        heading,
        "",
        "| Source URL | Fetched | Hash changed | Read in full | Reference file updated |",
        "|---|---|---|---|---|",
    ]
    not_fetched = not_reconciled = 0
    for url, feeds in sources.items():
        row = last.get(url, {})
        sha = row.get("sha256")
        fetched = "yes" if sha else "FAILED" if row.get("error") else "no"
        read = "no"
        if not sha:
            not_fetched += 1
        else:
            mappings = mappings_of(manifest, url, feeds)
            _, pending = review_status(state.get(url, {}), mappings, sha)
            if not pending:
                records = state[url]["reconciled"]
                read = f"yes ({max(records[key]['on'] for key in mappings)})"
            else:
                not_reconciled += 1
                if len(pending) < len(mappings):
                    names = ["(index)" if key == INDEX_KEY else key for key in pending]
                    read = f"no (pending: {', '.join(names)})"
        update = f"TODO ({', '.join(feeds)})" if feeds else "-"
        lines.append(
            f"| {cell(url)} | {fetched} | {cell(row.get('hash'))} | {cell(read)} | "
            f"{cell(update)} |"
        )
    failed = run.get("ok") is False
    scope = run.get("ref")
    if failed or scope or not_fetched or not_reconciled:
        verdict = (
            f"INCOMPLETE: of {len(sources)} source(s), {not_fetched} not fetched and "
            f"{not_reconciled} fetched but not reconciled."
        )
        if failed:
            verdict += " The last fetch failed."
        if scope:
            verdict += f" The last fetch was limited to {scope}; run a full one."
    else:
        verdict = f"complete: all {len(sources)} source(s) fetched and reconciled."
    lines += ["", f"Coverage {verdict}"]
    return "\n".join(lines) + "\n"


def report(manifest_path: Path, staging: Path, form: str = "coverage") -> int:
    manifest = load_manifest(manifest_path)
    try:
        run = json.loads((staging / "coverage.json").read_text(encoding="utf-8"))
        last = {row["url"]: row for row in run["sources"]}
        heading = f"Last staged run: {run['date']}, {'succeeded' if run['ok'] else 'FAILED'}."
    except (OSError, ValueError, KeyError, TypeError):
        run, last, heading = {}, {}, "No staged run; statuses come from the manifest."
    if form == "pr-table":
        if not last:
            heading = "No staged run, so no source counts as fetched."
        elif run.get("ref"):
            heading += f" Limited to {run['ref']}."
        print(render_pr_table(manifest, run, heading), end="")
        return 0
    state = manifest.get("state", {})
    rows = []
    for url, feeds in references_by_url(manifest).items():
        previous = last.get(url, {})
        staged = previous.get("staged")
        mappings = mappings_of(manifest, url, feeds)
        status, pending = review_status(state.get(url, {}), mappings)
        if previous.get("error"):
            status, pending = "failed", list(mappings)
        rows.append(
            {
                "url": url,
                "references": feeds,
                "index": url == manifest["index"],
                "status": status,
                "unreconciled": pending,
                "staged": staged if staged and (staging / staged).is_file() else None,
                "size": previous.get("size"),
                "final_url": previous.get("final_url"),
                "error": previous.get("error"),
            }
        )
    print(render_coverage(manifest_path.resolve().parent.name, heading, rows), end="")
    return 0


# -- release notes ------------------------------------------------------------


def parse_version(text: str) -> tuple[int, ...] | None:
    """A stable version as integers, or None for a prerelease or anything else."""
    if re.fullmatch(r"\d+(\.\d+)*", text):
        return tuple(int(part) for part in text.split("."))
    return None


class _PageText(HTMLParser):
    """Page text as lines, each with its heading level and enclosing containers."""

    VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())
    BLOCK = frozenset(
        "address article aside blockquote br dd details div dl dt figcaption figure footer "
        "h1 h2 h3 h4 h5 h6 header hr li main nav ol p pre section summary table tr ul".split()
    )
    SKIP = frozenset("script style svg template noscript title".split())
    CONTAINERS = frozenset(("li", "article", "section"))
    # The Codex docs changelog wraps each GitHub release body in an element with this
    # attribute; the rest of an entry is page chrome (install command, "View details").
    BODY_ATTRIBUTE = "data-release-body"

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int]] = []
        self.buffer: list[str] = []
        self.lines: list[tuple[str, int, tuple[int, ...], bool]] = []
        self.count = 0
        self.bodies: set[int] = set()
        self.links: dict[int, str] = {}

    def flush(self) -> None:
        raw, self.buffer = "".join(self.buffer), []
        tags = [tag for tag, _ in self.stack]
        if "pre" in tags:
            texts = [line.rstrip() for line in raw.strip("\n").split("\n")]
        else:
            texts = [" ".join(raw.split())]
        level = next((int(t[1]) for t in reversed(tags) if re.fullmatch(r"h[1-6]", t)), 0)
        block = next((t for t in reversed(tags) if t in self.BLOCK), "")
        containers = tuple(n for t, n in self.stack if t in self.CONTAINERS)
        in_body = any(n in self.bodies for _, n in self.stack)
        for text in texts:
            if text:
                line = f"- {text}" if block == "li" else text
                self.lines.append((line, level, containers, in_body))

    def handle_starttag(self, tag, attrs) -> None:
        if tag in self.BLOCK:
            self.flush()
        if tag == "li":  # an unclosed <li> ends where the next one in the same list starts
            for position in range(len(self.stack) - 1, -1, -1):
                if self.stack[position][0] in ("li", "ul", "ol"):
                    if self.stack[position][0] == "li":
                        del self.stack[position:]
                    break
        if tag not in self.VOID:
            self.count += 1
            self.stack.append((tag, self.count))
            if any(name == self.BODY_ATTRIBUTE for name, _ in attrs):
                self.bodies.add(self.count)
            href = dict(attrs).get("href") or ""
            skipped = any(t in self.SKIP for t, _ in self.stack)
            if tag == "a" and href.startswith(("https://", "http://")) and not skipped:
                # Keep the link target, as the release body's Markdown had it.
                self.buffer.append("[")
                self.links[self.count] = href

    def handle_startendtag(self, tag, attrs) -> None:
        if tag in self.BLOCK:
            self.flush()

    def handle_endtag(self, tag) -> None:
        for position in range(len(self.stack) - 1, -1, -1):
            if self.stack[position][0] == tag:
                for _, number in reversed(self.stack[position:]):
                    if number in self.links:
                        self.buffer.append(f"]({self.links.pop(number)})")
                if any(t in self.BLOCK for t, _ in self.stack[position:]):
                    self.flush()
                del self.stack[position:]
                return

    def handle_data(self, data) -> None:
        if not any(tag in self.SKIP for tag, _ in self.stack):
            self.buffer.append(data)


def html_sections(
    page: str, heading: re.Pattern, bodies: set[str] | None = None
) -> list[tuple[str, list[str]]]:
    """Split a page's text at each heading line; an entry also ends with its container.

    Versions whose entry has text inside a release-body element are added to ``bodies``.
    """
    parser = _PageText()
    parser.feed(page)
    parser.close()
    parser.flush()
    sections: list[tuple[str, list[str]]] = []
    current: list[str] | None = None
    version: str | None = None
    bound: int | None = None
    for text, level, containers, in_body in parser.lines:
        rendered = f"{'#' * level} {text}" if level else text
        match = heading.search(text)
        if match:
            current = [rendered]
            version = match.group("version")
            bound = containers[-1] if containers else None
            sections.append((version, current))
        elif current is not None:
            if bound is not None and bound not in containers:
                current = None
            else:
                current.append(rendered)
                if in_body and bodies is not None:
                    bodies.add(version)
    return sections


def markdown_sections(text: str, heading: re.Pattern) -> list[tuple[str, list[str]]]:
    """Split Markdown at each matching heading, ending also at a same or higher level one."""
    sections: list[tuple[str, list[str]]] = []
    current: list[str] | None = None
    level = 0
    fenced = False
    for line in text.replace("\r\n", "\n").split("\n"):
        # A heading inside a fenced example is text, not a release.
        match = None if fenced else heading.search(line)
        if match:
            current = [line]
            level = len(line) - len(line.lstrip("#"))
            sections.append((match.group("version"), current))
            continue
        if current is not None:
            if not fenced and level and re.match(rf"#{{1,{level}}}\s", line):
                current = None
            else:
                current.append(line)
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
    return sections


def github_list(url: str) -> list:
    """One page of a GitHub API listing."""
    token = os.environ.get("GITHUB_TOKEN")
    secret = {"Authorization": f"Bearer {token}"} if token else None
    _, content_type, body = request(url, "application/vnd.github+json", secret)
    require_type(url, content_type, ("application/json",))
    try:
        entries = json.loads(decode(url, body))
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            raise ValueError("not a list of objects")
    except ValueError as error:
        host = urllib.parse.urlsplit(url).netloc
        raise FetchError(f"unexpected response from {host} for {url}: {error}") from None
    return entries


def npm_inventory(config: dict) -> tuple[str, list[str]]:
    url = f"{NPM_REGISTRY}/{urllib.parse.quote(config['package'], safe='@')}"
    host = urllib.parse.urlsplit(url).netloc
    _, content_type, body = request(url, NPM_TYPES[0])
    require_type(url, content_type, NPM_TYPES)
    try:
        versions = json.loads(decode(url, body))["versions"]
        if not isinstance(versions, dict):
            raise ValueError("versions is not an object")
    except (ValueError, KeyError, TypeError) as error:
        raise FetchError(f"unexpected response from {host} for {url}: {error}") from None
    return host, list(versions)


def tag_inventory(config: dict) -> tuple[str, list[str]]:
    repo, prefix = config["repo"], config["tag_prefix"]
    host = urllib.parse.urlsplit(GITHUB_API).netloc
    versions: list[str] = []
    page = 1
    while True:
        url = f"{GITHUB_API}/repos/{repo}/tags?per_page={TAGS_PER_PAGE}&page={page}"
        entries = github_list(url)
        for entry in entries:
            name = entry.get("name")
            if not isinstance(name, str):
                raise FetchError(f"unexpected response from {host} for {url}: a tag has no name")
            if name.startswith(prefix):
                versions.append(name[len(prefix):])
        if len(entries) < TAGS_PER_PAGE:
            return host, versions
        page += 1


def json_list_inventory(config: dict) -> tuple[str, list[str]]:
    """Versions from a JSON document's ``data[list][*][field]``."""
    url = config["url"]
    host = urllib.parse.urlsplit(url).netloc
    _, content_type, body = request(url, "application/json")
    require_type(url, content_type, ("application/json",))
    try:
        names = [entry[config["field"]] for entry in json.loads(decode(url, body))[config["list"]]]
        if not all(isinstance(name, str) for name in names):
            raise ValueError("a release tag is not text")
    except (ValueError, KeyError, TypeError) as error:
        raise FetchError(f"unexpected response from {host} for {url}: {error!r}") from None
    prefix = config["tag_prefix"]
    return host, [name[len(prefix):] for name in names if name.startswith(prefix)]


INVENTORIES = {"npm": npm_inventory, "github-tags": tag_inventory, "json-list": json_list_inventory}


def check_inventory(
    inventory: dict, notes: dict, low: tuple, high: tuple, bounds: tuple[str, str]
) -> None:
    """Every stable release the inventory lists in the window must have been staged."""
    unverified = "inventory unverified, window incomplete"
    try:
        host, listed = INVENTORIES[inventory["type"]](inventory)
    except FetchError as error:
        raise FetchError(f"{unverified}: {error}") from None
    stable = {v: parse_version(v) for v in listed if re.fullmatch(r"\d+\.\d+\.\d+", v)}
    # An inventory without the upper bound is stale or the wrong one, and proves nothing.
    # A JSON list is truncated, so it covers the window only if it reaches back to the start.
    required = bounds if inventory["type"] == "json-list" else bounds[1:]
    absent = [version for version in required if version not in stable]
    if absent:
        raise FetchError(f"{unverified}: {host} does not list {', '.join(absent)}")
    staged = {parse_version(v) for v in notes}
    missing = sorted(
        (v for v, number in stable.items() if low < number <= high and number not in staged),
        key=parse_version,
    )
    if missing:
        raise FetchError(
            f"window incomplete: no release notes for {', '.join(missing)}, listed at {host}"
        )


def changelog_notes(config: dict, low: tuple, high: tuple, bounds: tuple[str, str]) -> dict:
    url = config["url"].replace("{to}", bounds[1])
    host = urllib.parse.urlsplit(url).netloc
    try:
        heading = re.compile(config["heading_regex"])
    except re.error as error:
        raise ManifestError(f"heading_regex does not compile: {error}") from None
    if "version" not in heading.groupindex:
        raise ManifestError("heading_regex needs a named 'version' group")

    is_html = config["type"] == "changelog-html"
    _, content_type, body = request(url)
    require_type(url, content_type, HTML_TYPES if is_html else DOC_TYPES)
    text = decode(url, body)
    with_body: set[str] = set()
    found = html_sections(text, heading, with_body) if is_html else markdown_sections(text, heading)
    sections: dict[str, list[str]] = {}
    for version, lines in found:
        sections.setdefault(version, []).extend(lines)

    for bound in bounds:
        if bound not in sections:
            raise FetchError(f"version {bound} not found at {host} ({url})")
    notes = {}
    for version, lines in sections.items():
        number = parse_version(version)
        if number is None or not low < number <= high:
            continue
        if not any(line.strip() for line in lines[1:]) or (is_html and version not in with_body):
            raise FetchError(f"version {version} has no release notes at {host} ({url})")
        notes[version] = "\n".join(lines).rstrip() + "\n"
    check_inventory(config["inventory"], notes, low, high, bounds)
    return notes


def github_notes(config: dict, low: tuple, high: tuple, bounds: tuple[str, str]) -> dict:
    repo, prefix = config["repo"], config["tag_prefix"]
    host = urllib.parse.urlsplit(GITHUB_API).netloc
    releases: dict[str, str] = {}
    page = 1
    while True:
        url = f"{GITHUB_API}/repos/{repo}/releases?per_page={PER_PAGE}&page={page}"
        entries = github_list(url)
        try:
            for entry in entries:
                tag = entry["tag_name"]
                if entry.get("draft") or entry.get("prerelease") or not tag.startswith(prefix):
                    continue
                version = tag[len(prefix):]
                number = parse_version(version)
                if number is None:
                    continue
                releases[version] = entry.get("body") or ""
        except (KeyError, TypeError, AttributeError) as error:
            raise FetchError(f"unexpected response from {host} for {url}: {error}") from None
        # Releases are listed by creation date, and a late patch to an older line can
        # list before a release inside the window, so only the last page ends the scan.
        if len(entries) < PER_PAGE:
            break
        page += 1
    for bound in bounds:
        if bound not in releases:
            raise FetchError(f"version {bound} not found in the releases of {repo} at {host}")
    notes = {v: body for v, body in releases.items() if low < parse_version(v) <= high}
    for version, body in notes.items():
        if not body.strip():
            raise FetchError(f"version {version} has no release notes in the releases of {repo} at {host}")
    # GitHub's release list can omit a release that exists, so it is not its own inventory.
    check_inventory(config["inventory"], notes, low, high, bounds)
    return notes


def release_notes(manifest_path: Path, staging: Path, line: str, start: str, end: str) -> int:
    manifest = load_manifest(manifest_path)
    config = manifest["release_notes"].get(line)
    if config is None or not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", line):
        raise ManifestError(
            f"unknown release line: {line} (known: {', '.join(manifest['release_notes'])})"
        )
    needed = {
        "github-releases": ("repo", "tag_prefix"),
        "changelog": ("url", "heading_regex"),
        "changelog-html": ("url", "heading_regex"),
    }
    kind = config.get("type") if isinstance(config, dict) else None
    if kind not in needed or not all(isinstance(config.get(key), str) for key in needed[kind]):
        raise ManifestError(f"release_notes[{line!r}] is not a valid release line")
    inventory = config.get("inventory")
    source = inventory.get("type") if isinstance(inventory, dict) else None
    if not isinstance(source, str) or source not in INVENTORY_KEYS or not all(
        isinstance(inventory.get(key), str) for key in INVENTORY_KEYS[source]
    ):
        raise ManifestError(
            f"release_notes[{line!r}] needs a valid inventory ({', '.join(INVENTORY_KEYS)})"
        )
    if source == "json-list" and not inventory["url"].startswith("https://"):
        raise ManifestError(f"release_notes[{line!r}].inventory.url must be an https URL")
    bounds = tuple(
        value.removeprefix(config.get("tag_prefix") or "v").removeprefix("v")
        for value in (start, end)
    )
    low, high = (parse_version(value) for value in bounds)
    if low is None or high is None:
        raise ManifestError(f"--from and --to must be stable versions: {start}, {end}")
    if low > high:
        raise ManifestError(f"--from {start} is newer than --to {end}")

    folder = staging / "release-notes" / line
    if folder.exists():
        shutil.rmtree(folder)
    try:
        collect = github_notes if kind == "github-releases" else changelog_notes
        notes = collect(config, low, high, bounds)
        folder.mkdir(parents=True)
        versions = sorted(notes, key=parse_version)
        for version in versions:
            (folder / f"{version}.md").write_bytes(notes[version].encode("utf-8"))
        index = [f"# Release notes: {line}, after {bounds[0]} up to {bounds[1]}", ""]
        index += [f"- [{version}]({version}.md)" for version in versions] or ["None."]
        (folder / "index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    except (FetchError, OSError) as error:
        shutil.rmtree(folder, ignore_errors=True)
        print(f"ERROR: release notes for {line}, {bounds[0]} to {bounds[1]}: {error}")
        return 1
    print(f"{len(versions)} version(s): {', '.join(versions) or 'none'}\nStaged in {folder}")
    return 0


# -- command line -------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--manifest", type=Path, help="for tests: another manifest")
    common.add_argument("--staging", type=Path, help="for tests: another staging folder")

    parser = argparse.ArgumentParser(
        prog="update-references.py",
        description="Fetch a skill's upstream sources and track reconciliation.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("fetch", parents=[common], help="stage sources and report coverage")
    one.add_argument("--ref", help="only one reference file's URLs")
    notes = commands.add_parser(
        "release-notes", parents=[common], help="stage raw release notes for a version window"
    )
    notes.add_argument("--line", required=True)
    notes.add_argument("--from", dest="start", required=True, help="excluded lower bound")
    notes.add_argument("--to", dest="end", required=True, help="included upper bound")
    accept = commands.add_parser(
        "reconcile", parents=[common], help="record that references match the fetched sources"
    )
    target = accept.add_mutually_exclusive_group(required=True)
    target.add_argument("--url", nargs="+", action="extend")
    target.add_argument("--ref", nargs="+", action="extend")
    summary = commands.add_parser("report", parents=[common], help="print the coverage report")
    summary.add_argument(
        "--format",
        choices=("coverage", "pr-table"),
        default="coverage",
        help="pr-table: the 'Sources checked' table for a refresh PR",
    )
    args = parser.parse_args(argv)

    manifest = args.manifest or Path(__file__).resolve().parents[1] / MANIFEST_NAME
    staging = args.staging or staging_dir(manifest.resolve().parent)
    try:
        if args.command == "fetch":
            return fetch(manifest, staging, args.ref)
        if args.command == "release-notes":
            return release_notes(manifest, staging, args.line, args.start, args.end)
        if args.command == "reconcile":
            return reconcile(manifest, args.url, args.ref)
        return report(manifest, staging, args.format)
    except ManifestError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
