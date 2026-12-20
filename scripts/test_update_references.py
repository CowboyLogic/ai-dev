"""Tests for scripts/update_references.py, the canonical copy of update-references.py.

Every request is served by a local http.server. Requests for real hosts are rewritten to
it, and any other host fails the test, so nothing here touches the network.

    python -m unittest discover -s scripts -v
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import update_references as ur  # noqa: E402

CODEX_PAGE = SCRIPTS / "fixtures" / "codex-changelog.html"


class Server:
    """Serves whatever ``routes`` holds: path -> (status, content type, body, headers)."""

    def __init__(self) -> None:
        server = self
        self.routes: dict[str, tuple] = {}
        self.requests: list[tuple[str, dict]] = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                server.requests.append((self.path, dict(self.headers)))
                status, content_type, body, headers = server.routes.get(
                    self.path, (404, "text/plain", b"not found", {})
                )
                self.send_response(status)
                if content_type:
                    self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                for name, value in headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args) -> None:
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True).start()

    def add(self, path, body=b"", content_type="text/markdown", status=200, headers=None) -> str:
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.routes[path] = (status, content_type, body, headers or {})
        return self.base + path

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


REAL_HOSTS = (
    "api.github.com",
    "docs.github.com",
    "raw.githubusercontent.com",
    "learn.chatgpt.com",
    "registry.npmjs.org",
    "opencode.ai",
)

NPM = {"type": "npm", "package": "@o/p"}
NPM_PATH = "/registry.npmjs.org/@o%2Fp"


class Case(unittest.TestCase):
    def setUp(self) -> None:
        self.server = Server()
        self.addCleanup(self.server.close)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name).resolve()
        self.manifest = self.tmp / "skill" / "sources.json"
        self.manifest.parent.mkdir()
        self.staging = self.tmp / "staging"

        real_open = ur.open_url

        def local_only(url, headers, secret_headers=None):
            parsed = urllib.parse.urlsplit(url)
            target = url
            if parsed.hostname != "127.0.0.1":
                if parsed.netloc not in REAL_HOSTS:
                    raise AssertionError(f"test tried to reach {url}")
                query = f"?{parsed.query}" if parsed.query else ""
                target = f"{self.server.base}/{parsed.netloc}{parsed.path}{query}"
            final, content_type, body = real_open(target, headers, secret_headers)
            return (url if final == target else final), content_type, body

        patches = [
            mock.patch.object(ur, "open_url", local_only),
            mock.patch.dict(os.environ, {"no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("GITHUB_TOKEN", None)

    # -- helpers --------------------------------------------------------------

    def npm(self, *versions: str) -> None:
        payload = {"name": "@o/p", "versions": {version: {} for version in versions}}
        self.server.add(NPM_PATH, json.dumps(payload), "application/vnd.npm.install-v1+json")

    def write_manifest(self, references=None, release_notes=None, state=None, index=None) -> None:
        data = {
            "schema_version": 1,
            "index": index or self.server.add("/llms.txt", "index\n", "text/plain"),
            "release_notes": release_notes or {},
            "references": {
                name: {"covers": "test", "urls": urls}
                for name, urls in (references or {}).items()
            },
            "authored": {},
        }
        if state is not None:
            data["state"] = state
        self.manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def data(self) -> dict:
        return json.loads(self.manifest.read_text(encoding="utf-8"))

    def run_script(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            try:
                code = ur.main(
                    [*args, "--manifest", str(self.manifest), "--staging", str(self.staging)]
                )
            except SystemExit as exit_:
                code = exit_.code
        return code, output.getvalue()

    def rows(self) -> dict[str, dict]:
        run = json.loads((self.staging / "coverage.json").read_text(encoding="utf-8"))
        return {row["url"]: row for row in run["sources"]}

    def staged(self) -> list[str]:
        folder = self.staging / "sources"
        return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


class FetchTest(Case):
    def test_successful_fetch_does_not_count_as_reconciliation(self) -> None:
        url = self.server.add("/page.md", "version A\n")
        self.write_manifest({"references/a.md": [url]})
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.rows()[url]["status"], "new")
        self.assertEqual(self.run_script("reconcile", "--url", url)[0], 0)
        accepted = self.data()["state"][url]["reconciled"]["references/a.md"]["sha256"]

        self.server.add("/page.md", "version B\n")
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.rows()[url]["status"], "changed")
        # The review stops here. The same body B is served again.
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.rows()[url]["status"], "changed")
        self.assertEqual(
            self.data()["state"][url]["reconciled"]["references/a.md"]["sha256"], accepted
        )
        self.assertNotEqual(self.data()["state"][url]["fetched"]["sha256"], accepted)

        self.assertEqual(self.run_script("reconcile", "--url", url)[0], 0)
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.rows()[url]["status"], "unchanged")

    def test_fetch_writes_only_fetched_state(self) -> None:
        url = self.server.add("/page.md", "body\n")
        self.write_manifest({"references/a.md": [url]})
        self.assertEqual(self.run_script("fetch")[0], 0)
        state = self.data()["state"]
        self.assertEqual(set(state), {url, self.data()["index"]})
        for record in state.values():
            self.assertEqual(set(record), {"fetched"})

    def test_one_failure_in_three_keeps_nothing_and_records_nothing(self) -> None:
        good = self.server.add("/good.md", "good\n")
        other = self.server.add("/other.md", "other\n")
        bad = self.server.base + "/missing.md"
        self.write_manifest({"references/a.md": [good, bad, other]})
        before = self.manifest.read_bytes()
        code, output = self.run_script("fetch")
        self.assertEqual(code, 1, output)
        self.assertEqual(self.staged(), [])
        self.assertEqual(self.manifest.read_bytes(), before)
        self.assertEqual(self.rows()[bad]["status"], "failed")
        self.assertIn("404", self.rows()[bad]["error"])
        self.assertIsNone(self.rows()[good]["staged"])
        report = (self.staging / "coverage.md").read_text(encoding="utf-8")
        self.assertIn(f"| {bad} | failed |", report)
        self.assertIn("- failed: 1", report)

    def test_a_failed_run_removes_the_previous_runs_bodies(self) -> None:
        url = self.server.add("/page.md", "body\n")
        self.write_manifest({"references/a.md": [url]})
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertTrue(self.staged())
        self.server.add("/page.md", "gone", status=500)
        self.assertEqual(self.run_script("fetch")[0], 1)
        self.assertEqual(self.staged(), [])

    def test_html_fails_and_names_the_type(self) -> None:
        url = self.server.add("/page", "<html></html>", "text/html; charset=utf-8")
        self.write_manifest({"references/a.md": [url]})
        code, output = self.run_script("fetch")
        self.assertEqual(code, 1, output)
        self.assertIn("'text/html'", output)

    def test_missing_content_type_and_empty_body_fail(self) -> None:
        untyped = self.server.add("/untyped", "text", content_type=None)
        empty = self.server.add("/empty.md", "  \n")
        self.write_manifest({"references/a.md": [untyped, empty]})
        code, output = self.run_script("fetch")
        self.assertEqual(code, 1, output)
        self.assertIn("(none)", self.rows()[untyped]["error"])
        self.assertIn("empty body", self.rows()[empty]["error"])

    def test_requests_ask_for_markdown(self) -> None:
        url = self.server.add("/page.md", "body\n")
        self.write_manifest({"references/a.md": [url]})
        self.run_script("fetch")
        self.assertEqual({headers["Accept"] for _, headers in self.server.requests}, {"text/markdown"})

    def test_docs_github_com_page_maps_to_the_article_api(self) -> None:
        page = "https://docs.github.com/en/copilot/hooks"
        self.assertEqual(
            ur.to_fetch_url(page),
            "https://docs.github.com/api/article/body?pathname=/en/copilot/hooks",
        )
        self.server.add("/docs.github.com/api/article/body?pathname=/en/copilot/hooks", "hooks\n")
        self.write_manifest({"references/a.md": [page]})
        code, output = self.run_script("fetch")
        self.assertEqual(code, 0, output)
        self.assertIsNone(self.rows()[page]["final_url"])
        self.assertEqual(self.data()["references"]["references/a.md"]["urls"], [page])

    def test_redirects_are_recorded(self) -> None:
        target = self.server.add("/new.md", "moved\n")
        for status in (301, 308):
            with self.subTest(status=status):
                url = self.server.add(f"/old{status}.md", status=status, headers={"Location": target})
                self.write_manifest({"references/a.md": [url]})
                code, output = self.run_script("fetch")
                self.assertEqual(code, 0, output)
                self.assertEqual(self.rows()[url]["final_url"], target)
                report = (self.staging / "coverage.md").read_text(encoding="utf-8")
                self.assertIn(f"| {target} |", report)

    def test_same_basename_stages_to_two_files(self) -> None:
        first = self.server.add("/docs/mcp.md", "one\n")
        second = self.server.add("/v2/docs/mcp.md", "two\n")
        third = self.server.add("/docs/mcp.md?surface=cli", "three\n")
        self.write_manifest({"references/mcp.md": [first, third], "references/v2/mcp.md": [second]})
        self.assertEqual(self.run_script("fetch")[0], 0)
        rows = self.rows()
        names = {rows[url]["staged"] for url in (first, second, third)}
        self.assertEqual(len(names), 3, names)
        self.assertEqual((self.staging / rows[second]["staged"]).read_text(), "two\n")
        self.assertEqual(rows[second]["references"], ["references/v2/mcp.md"])

    def test_a_shared_url_is_fetched_once_and_lists_every_reference(self) -> None:
        url = self.server.add("/shared.md", "shared\n")
        self.write_manifest({"references/a.md": [url], "references/b.md": [url]}, index=url)
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(len(self.server.requests), 1)
        self.assertEqual(self.rows()[url]["references"], ["references/a.md", "references/b.md"])
        self.assertTrue(self.rows()[url]["index"])

    def test_ref_limits_the_fetch_to_one_reference(self) -> None:
        first = self.server.add("/a.md", "a\n")
        second = self.server.add("/b.md", "b\n")
        self.write_manifest({"references/a.md": [first], "references/b.md": [second]})
        self.assertEqual(self.run_script("fetch", "--ref", "references/b.md")[0], 0)
        self.assertEqual(list(self.rows()), [second])
        self.assertEqual(list(self.data()["state"]), [second])

    def test_normalization(self) -> None:
        self.assertEqual(
            ur.normalize("\n\na  \r\nb\t\r\n\r\n\r\n"), ur.normalize("a\nb")
        )
        self.assertEqual(
            ur.normalize('{"b": 1, "a": [1, 2]}', is_json=True),
            ur.normalize('{"a":[1,2],"b":1}', is_json=True),
        )

    def test_cosmetic_differences_do_not_change_the_hash(self) -> None:
        page = self.server.add("/page.md", "one\ntwo\n")
        config = self.server.add("/config.json", '{"a": 1, "b": 2}', "application/json")
        self.write_manifest({"references/a.md": [page, config]})
        self.run_script("fetch")
        self.run_script("reconcile", "--ref", "references/a.md")
        self.server.add("/page.md", "\r\none  \r\ntwo\r\n\r\n")
        self.server.add("/config.json", '{\n "b": 2,\n "a": 1\n}', "application/json")
        self.run_script("fetch")
        self.assertEqual(self.rows()[page]["status"], "unchanged")
        self.assertEqual(self.rows()[config]["status"], "unchanged")

    def test_invalid_json_fails(self) -> None:
        url = self.server.add("/config.json", "{oops", "application/json")
        self.write_manifest({"references/a.md": [url]})
        code, output = self.run_script("fetch")
        self.assertEqual(code, 1, output)
        self.assertIn("invalid JSON", output)

    def test_the_token_is_never_sent_to_a_doc_source(self) -> None:
        url = self.server.add("/page.md", "body\n")
        self.write_manifest({"references/a.md": [url]})
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "secret-token"}):
            self.run_script("fetch")
        self.assertFalse([h for _, h in self.server.requests if "Authorization" in h])


class ReconcileAndReportTest(Case):
    def test_unknown_url_fails(self) -> None:
        url = self.server.add("/a.md", "a\n")
        self.write_manifest({"references/a.md": [url]})
        self.run_script("fetch")
        before = self.manifest.read_bytes()
        code, output = self.run_script("reconcile", "--url", url, "https://example.invalid/x")
        self.assertEqual(code, 1, output)
        self.assertIn("unknown URL", output)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_url_with_no_fetched_state_fails(self) -> None:
        url = self.server.add("/a.md", "a\n")
        self.write_manifest({"references/a.md": [url]})
        before = self.manifest.read_bytes()
        for args in (["--url", url], ["--ref", "references/a.md"]):
            code, output = self.run_script("reconcile", *args)
            self.assertEqual(code, 1, output)
            self.assertIn("no successful fetch", output)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_report_shows_status_from_the_manifest_and_last_run(self) -> None:
        url = self.server.add("/a.md", "a\n")
        self.write_manifest({"references/a.md": [url]})
        code, output = self.run_script("report")
        self.assertEqual(code, 0, output)
        self.assertIn(f"| {url} | new |", output)
        self.run_script("fetch")
        self.run_script("reconcile", "--ref", "references/a.md")
        code, output = self.run_script("report")
        self.assertEqual(code, 0, output)
        self.assertIn(f"| {url} | unchanged |", output)
        self.assertIn("sources/", output)

        self.server.add("/a.md", "x", status=500)
        self.run_script("fetch")
        code, output = self.run_script("report")
        self.assertEqual(code, 0, output)
        self.assertIn(f"| {url} | failed |", output)

    def test_usage_and_manifest_errors_exit_2(self) -> None:
        self.write_manifest({"references/a.md": [self.server.add("/a.md", "a\n")]})
        for args in (
            [],
            ["--all"],
            ["fetch", "--ref", "references/nope.md"],
            ["reconcile"],
            ["reconcile", "--ref", "references/nope.md"],
            ["release-notes", "--line", "nope", "--from", "1.0.0", "--to", "2.0.0"],
        ):
            with self.subTest(args=args):
                self.assertEqual(self.run_script(*args)[0], 2)
        self.manifest.write_text('{"schema_version": 2}')
        self.assertEqual(self.run_script("fetch")[0], 2)
        self.manifest.write_text("not json")
        self.assertEqual(self.run_script("report")[0], 2)
        self.manifest.unlink()
        self.assertEqual(self.run_script("fetch")[0], 2)


class PrTableTest(Case):
    def table(self) -> tuple[dict[str, list[str]], str]:
        code, output = self.run_script("report", "--format", "pr-table")
        self.assertEqual(code, 0, output)
        cells = (
            [cell.strip() for cell in line.strip("|").split("|")]
            for line in output.splitlines()
            if line.startswith("| http")
        )
        return {row[0]: row[1:] for row in cells}, output

    def test_one_row_per_source_and_incomplete_until_reconciled(self) -> None:
        url = self.server.add("/page.md", "version A\n")
        self.write_manifest({"references/a.md": [url], "references/b.md": [url]})
        index = self.data()["index"]
        self.assertEqual(self.run_script("fetch")[0], 0)
        rows, output = self.table()
        self.assertIn("| Source URL | Fetched | Hash changed | Read in full |", output)
        self.assertEqual(list(rows), [index, url])
        self.assertEqual(rows[index], ["yes", "new", "no", "-"])
        self.assertEqual(
            rows[url], ["yes", "new", "no", "TODO (references/a.md, references/b.md)"]
        )
        self.assertIn("Coverage INCOMPLETE: of 2 source(s), 0 not fetched and 2", output)

    def test_complete_keeps_what_the_fetch_saw_after_reconcile(self) -> None:
        url = self.server.add("/page.md", "version A\n")
        self.write_manifest({"references/a.md": [url]})
        index = self.data()["index"]
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.run_script("reconcile", "--url", url, index)[0], 0)
        self.server.add("/page.md", "version B\n")
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.table()[0][url][:3], ["yes", "yes", "no"])
        self.assertEqual(self.run_script("reconcile", "--url", url)[0], 0)
        rows, output = self.table()
        self.assertEqual(rows[url][:3], ["yes", "yes", f"yes ({ur.today()})"])
        self.assertEqual(rows[index][:2], ["yes", "no"])
        self.assertIn("Coverage complete: all 2 source(s)", output)

    def test_a_failed_fetch_is_never_complete(self) -> None:
        url = self.server.add("/page.md", "version A\n")
        self.write_manifest({"references/a.md": [url]})
        index = self.data()["index"]
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.run_script("reconcile", "--url", url, index)[0], 0)
        self.server.add("/page.md", status=500)
        self.assertEqual(self.run_script("fetch")[0], 1)
        rows, output = self.table()
        self.assertEqual(rows[url][:3], ["FAILED", "-", "no"])
        self.assertIn("Coverage INCOMPLETE: of 2 source(s), 1 not fetched and 0", output)
        self.assertIn("The last fetch failed.", output)

        # Dropping the failed URL does not turn a failed run into a complete one.
        self.write_manifest({}, state=self.data()["state"], index=index)
        self.assertIn("Coverage INCOMPLETE: of 1 source(s), 0 not fetched", self.table()[1])

    def test_a_shared_url_is_read_only_when_every_mapping_is_reconciled(self) -> None:
        a, b = "references/a.md", "references/b.md"
        url = self.server.add("/shared.md", "same bytes\n")
        self.write_manifest({a: [url], b: [url]})
        index = self.data()["index"]
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.run_script("reconcile", "--url", index)[0], 0)
        self.assertEqual(self.run_script("reconcile", "--ref", a)[0], 0)
        rows, output = self.table()
        update = f"TODO ({a}, {b})"
        self.assertEqual(rows[url], ["yes", "new", f"no (pending: {b})", update])
        self.assertIn("0 not fetched and 1 fetched but not reconciled.", output)

        # A pending mapping is not a changed body.
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.rows()[url]["status"], "changed")
        self.assertEqual(self.table()[0][url], ["yes", "no", f"no (pending: {b})", update])

        self.assertEqual(self.run_script("reconcile", "--ref", b)[0], 0)
        rows, output = self.table()
        self.assertEqual(rows[url][2], f"yes ({ur.today()})")
        self.assertIn("Coverage complete: all 2 source(s)", output)

        data = self.data()
        data["references"][a]["covers"] = "test, and a new topic"
        self.manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        rows, output = self.table()
        self.assertEqual(rows[url][2], f"no (pending: {a})")
        self.assertIn("Coverage INCOMPLETE", output)

    def test_a_scoped_fetch_of_every_url_is_still_incomplete(self) -> None:
        index = self.server.add("/llms.txt", "index\n", "text/plain")
        url = self.server.add("/page.md", "page\n")
        self.write_manifest({"references/a.md": [index, url]}, index=index)
        self.assertEqual(self.run_script("fetch", "--ref", "references/a.md")[0], 0)
        self.assertEqual(self.run_script("reconcile", "--url", index, url)[0], 0)
        rows, output = self.table()
        self.assertEqual({row[0] for row in rows.values()}, {"yes"})
        self.assertIn(
            "Coverage INCOMPLETE: of 2 source(s), 0 not fetched and 0 fetched but not "
            "reconciled. The last fetch was limited to references/a.md; run a full one.",
            output,
        )

        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertIn("Coverage complete: all 2 source(s)", self.table()[1])

    def test_sources_outside_the_last_fetch_are_not_fetched(self) -> None:
        first = self.server.add("/a.md", "a\n")
        second = self.server.add("/b.md", "b\n")
        self.write_manifest({"references/a.md": [first], "references/b.md": [second]})
        index = self.data()["index"]
        self.assertEqual(self.run_script("fetch")[0], 0)
        self.assertEqual(self.run_script("reconcile", "--url", first, second, index)[0], 0)
        self.assertEqual(self.run_script("fetch", "--ref", "references/a.md")[0], 0)
        rows, output = self.table()
        self.assertIn("Limited to references/a.md.", output)
        self.assertEqual(rows[second][:3], ["no", "-", "no"])
        self.assertIn("2 not fetched", output)

        shutil.rmtree(self.staging)
        rows, output = self.table()
        self.assertIn("No staged run", output)
        self.assertEqual({row[0] for row in rows.values()}, {"no"})
        self.assertIn("3 not fetched", output)


class MappingTest(Case):
    A, B = "references/a.md", "references/b.md"

    def setUp(self) -> None:
        super().setUp()
        self.url = self.server.add("/shared.md", "same bytes\n")

    def fetch(self) -> dict:
        code, output = self.run_script("fetch")
        self.assertEqual(code, 0, output)
        return self.rows()[self.url]

    def keep_state(self, references) -> None:
        """Rewrite the manifest's mappings, keeping what has been recorded."""
        self.write_manifest(references, state=self.data()["state"], index=self.data()["index"])

    def test_a_new_mapping_of_a_reconciled_url_is_unreconciled(self) -> None:
        self.write_manifest({self.A: [self.url]})
        self.fetch()
        self.assertEqual(self.run_script("reconcile", "--url", self.url)[0], 0)
        self.assertEqual(self.fetch()["status"], "unchanged")

        self.keep_state({self.A: [self.url], self.B: [self.url]})
        row = self.fetch()
        self.assertEqual(row["status"], "changed")
        self.assertEqual(row["unreconciled"], [self.B])
        report = (self.staging / "coverage.md").read_text(encoding="utf-8")
        self.assertIn(f"- {self.url} (changed): {self.B}", report)

    def test_reconciling_one_reference_leaves_the_others_of_a_shared_url(self) -> None:
        self.write_manifest({self.A: [self.url], self.B: [self.url]})
        self.assertEqual(self.fetch()["status"], "new")
        self.assertEqual(self.run_script("reconcile", "--ref", self.A)[0], 0)
        self.assertEqual(list(self.data()["state"][self.url]["reconciled"]), [self.A])
        row = self.fetch()
        self.assertEqual(row["status"], "changed")
        self.assertEqual(row["unreconciled"], [self.B])
        self.assertIn(f"| {self.url} | changed |", self.run_script("report")[1])

        self.assertEqual(self.run_script("reconcile", "--ref", self.B)[0], 0)
        self.assertEqual(self.fetch()["status"], "unchanged")

    def test_changing_covers_unreconciles_that_reference(self) -> None:
        self.write_manifest({self.A: [self.url], self.B: [self.url]})
        self.fetch()
        self.assertEqual(self.run_script("reconcile", "--url", self.url)[0], 0)
        data = self.data()
        data["references"][self.A]["covers"] = "test, and a new topic"
        self.manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        row = self.fetch()
        self.assertEqual(row["status"], "changed")
        self.assertEqual(row["unreconciled"], [self.A])

    def test_the_index_is_its_own_mapping_without_covers(self) -> None:
        self.write_manifest({self.A: [self.url]}, index=self.url)
        self.assertEqual(self.fetch()["unreconciled"], ["index", self.A])
        self.assertEqual(self.run_script("reconcile", "--ref", self.A)[0], 0)
        self.assertEqual(self.fetch()["unreconciled"], ["index"])
        self.assertEqual(self.run_script("reconcile", "--url", self.url)[0], 0)
        records = self.data()["state"][self.url]["reconciled"]
        self.assertEqual(set(records["index"]), {"sha256", "on"})
        self.assertEqual(set(records[self.A]), {"sha256", "covers_sha256", "on"})
        self.assertEqual(records[self.A]["covers_sha256"], ur.digest("test"))
        self.assertEqual(self.fetch()["status"], "unchanged")


class GitHubReleasesTest(Case):
    LINE = {
        "v1": {"type": "github-releases", "repo": "o/r", "tag_prefix": "rust-v", "inventory": NPM}
    }
    PATH = "/api.github.com/repos/o/r/releases?per_page={}&page={}"

    def releases(self, *entries, page=1) -> None:
        payload = []
        for tag, *flags in entries:
            payload.append(
                {
                    "tag_name": tag,
                    "body": f"notes for {tag}\r\n(#7)",
                    "prerelease": "prerelease" in flags,
                    "draft": "draft" in flags,
                }
            )
        self.server.add(self.PATH.format(ur.PER_PAGE, page), json.dumps(payload), "application/json")

    def notes(self, start: str, end: str) -> tuple[int, str]:
        return self.run_script("release-notes", "--line", "v1", "--from", start, "--to", end)

    def versions(self) -> list[str]:
        folder = self.staging / "release-notes" / "v1"
        return sorted(p.stem for p in folder.glob("*.md") if p.stem != "index") if folder.exists() else []

    def setUp(self) -> None:
        super().setUp()
        self.npm("0.1.0", "0.2.0", "0.3.0")
        self.write_manifest(release_notes=self.LINE)

    def github_requests(self) -> list[tuple[str, dict]]:
        return [r for r in self.server.requests if r[0].startswith("/api.github.com/")]

    def test_a_release_the_github_list_omits_fails_the_window(self) -> None:
        # 0.2.0 was published, but the release list does not show it.
        self.releases(("rust-v0.3.0",), ("rust-v0.1.0",))
        code, output = self.notes("0.1.0", "0.3.0")
        self.assertEqual(code, 1, output)
        self.assertIn("no release notes for 0.2.0, listed at registry.npmjs.org", output)
        self.assertEqual(self.versions(), [])

    def test_window_excludes_from_includes_to_and_skips_prereleases(self) -> None:
        self.releases(
            ("rust-v0.3.1",),
            ("rust-v0.3.0",),
            ("rust-v0.3.0-alpha.1",),
            ("rust-v0.2.9", "prerelease"),
            ("rust-v0.2.8", "draft"),
            ("other-v0.2.7",),
            ("rust-v0.2.0",),
            ("rust-v0.1.0",),
            ("rust-v0.0.9",),
        )
        code, output = self.notes("rust-v0.1.0", "0.3.0")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.versions(), ["0.2.0", "0.3.0"])
        folder = self.staging / "release-notes" / "v1"
        self.assertEqual((folder / "0.2.0.md").read_bytes(), b"notes for rust-v0.2.0\r\n(#7)")
        index = (folder / "index.md").read_text()
        self.assertLess(index.index("0.2.0.md"), index.index("0.3.0.md"))

    def test_pages_until_the_last_page_past_a_late_patch(self) -> None:
        with mock.patch.object(ur, "PER_PAGE", 2):
            self.releases(("rust-v0.3.0",), ("rust-v0.1.1",), page=1)
            # 0.1.1 was published after 0.2.0, so the lower bound is met before 0.2.0 is.
            self.releases(("rust-v0.2.0",), ("rust-v0.1.0",), page=2)
            self.releases(("rust-v0.0.9",), page=3)
            code, output = self.notes("0.1.1", "0.3.0")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.versions(), ["0.2.0", "0.3.0"])
        self.assertEqual(len(self.github_requests()), 3)

    def test_a_page_of_old_patches_does_not_end_the_scan(self) -> None:
        with mock.patch.object(ur, "PER_PAGE", 2):
            # Both bounds on page 1, a full page of prereleases and older-line patches on
            # page 2, and an in-window release on page 3.
            self.releases(("rust-v1.21.0",), ("rust-v1.19.6",), page=1)
            self.releases(("rust-v1.22.0-rc.1", "prerelease"), ("rust-v1.18.9",), page=2)
            self.releases(("rust-v1.20.0",), page=3)
            self.npm("1.19.6", "1.20.0", "1.21.0")
            code, output = self.notes("1.19.6", "1.21.0")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.versions(), ["1.20.0", "1.21.0"])

    def test_missing_bound_fails_and_names_host_and_version(self) -> None:
        self.releases(("rust-v0.2.0",), ("rust-v0.1.0",))
        for start, end, missing in (("0.1.0", "0.9.0", "0.9.0"), ("0.0.5", "0.2.0", "0.0.5")):
            with self.subTest(missing=missing):
                code, output = self.notes(start, end)
                self.assertEqual(code, 1, output)
                self.assertIn(f"version {missing} not found", output)
                self.assertIn("api.github.com", output)
                self.assertEqual(self.versions(), [])

    def test_an_empty_release_in_the_window_fails(self) -> None:
        for empty in (None, "", "  \r\n"):
            with self.subTest(body=empty):
                payload = [
                    {"tag_name": "rust-v0.3.0", "body": "notes", "prerelease": False, "draft": False},
                    {"tag_name": "rust-v0.2.0", "body": empty, "prerelease": False, "draft": False},
                    {"tag_name": "rust-v0.1.0", "body": empty, "prerelease": False, "draft": False},
                ]
                self.server.add(
                    self.PATH.format(ur.PER_PAGE, 1), json.dumps(payload), "application/json"
                )
                code, output = self.notes("0.1.0", "0.3.0")
                self.assertEqual(code, 1, output)
                self.assertIn("version 0.2.0 has no release notes", output)
                self.assertIn("api.github.com", output)
                self.assertEqual(self.versions(), [])
                # The lower bound is outside the window, so its empty body does not matter.
                code, output = self.notes("0.2.0", "0.3.0")
                self.assertEqual(code, 0, output)
                self.assertEqual(self.versions(), ["0.3.0"])

    def test_a_403_fails_and_names_the_host(self) -> None:
        self.releases(("rust-v0.2.0",), ("rust-v0.1.0",))
        self.assertEqual(self.notes("0.1.0", "0.2.0")[0], 0)
        self.server.add(
            self.PATH.format(ur.PER_PAGE, 1),
            "GitHub access to this repository is not enabled for this session.",
            "text/plain",
            status=403,
        )
        code, output = self.notes("0.1.0", "0.2.0")
        self.assertEqual(code, 1, output)
        self.assertIn("HTTP 403", output)
        self.assertIn("api.github.com", output)
        self.assertIn("not enabled for this session", output)
        self.assertIn("0.2.0", output)
        self.assertEqual(self.versions(), [])

    def test_the_token_is_sent_but_never_printed_or_staged(self) -> None:
        self.releases(("rust-v0.2.0",), ("rust-v0.1.0",))
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "secret-token"}):
            code, output = self.notes("0.1.0", "0.2.0")
            self.assertEqual(code, 0, output)
            self.assertEqual(self.github_requests()[-1][1]["Authorization"], "Bearer secret-token")
            self.assertNotIn("Authorization", dict(self.server.requests)[NPM_PATH])
            self.server.add(self.PATH.format(ur.PER_PAGE, 1), "bad secret-token", "text/plain", 401)
            code, failure = self.notes("0.1.0", "0.2.0")
        self.assertEqual(code, 1)
        self.assertNotIn("secret-token", output + failure)
        self.assertIn("***", failure)

    def test_the_token_does_not_follow_a_redirect(self) -> None:
        elsewhere = self.server.add("/elsewhere", "[]", "application/json")
        self.server.add(self.PATH.format(ur.PER_PAGE, 1), status=302, headers={"Location": elsewhere})
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "secret-token"}):
            self.notes("0.1.0", "0.2.0")
        followed = [headers for path, headers in self.server.requests if path == "/elsewhere"]
        self.assertEqual(len(followed), 1)
        self.assertNotIn("Authorization", followed[0])

    def test_no_token_means_no_authorization_header(self) -> None:
        self.releases(("rust-v0.2.0",), ("rust-v0.1.0",))
        self.notes("0.1.0", "0.2.0")
        self.assertNotIn("Authorization", self.github_requests()[-1][1])

    def test_bad_bounds_exit_2(self) -> None:
        for start, end in (("0.2.0", "0.1.0"), ("0.1.0-alpha.1", "0.2.0"), ("", "0.2.0")):
            with self.subTest(start=start, end=end):
                self.assertEqual(self.notes(start, end)[0], 2)


class ChangelogTest(Case):
    TEXT = (
        "# Changelog\r\n\r\n## 1.3.0\r\n\r\n- three\r\n\r\n```sh\r\n# a comment\r\n```\r\n\r\n"
        "- still three\r\n\r\n## 1.3.0-rc.1\r\n\r\n- candidate\r\n\r\n## 1.2.0\r\n\r\n### Fixes\r\n\r\n"
        "- two\r\n\r\n## 1.1.0\r\n\r\n- one\r\n"
    )

    def setUp(self) -> None:
        super().setUp()
        self.server.add("/raw.githubusercontent.com/o/r/main/CHANGELOG.md", self.TEXT, "text/plain")
        self.line = {
            "type": "changelog",
            "url": "https://raw.githubusercontent.com/o/r/main/CHANGELOG.md",
            "heading_regex": r"^## (?P<version>\d+\.\d+\.\d+)\s*$",
            "inventory": NPM,
        }
        self.npm("1.1.0", "1.2.0", "1.3.0-rc.1", "1.3.0")
        self.write_manifest(release_notes={"default": self.line})

    def notes(self, start: str, end: str) -> tuple[int, str]:
        return self.run_script("release-notes", "--line", "default", "--from", start, "--to", end)

    def read(self, version: str) -> str:
        return (self.staging / "release-notes" / "default" / f"{version}.md").read_text()

    def test_a_heading_inside_a_fenced_example_is_not_a_release(self) -> None:
        text = (
            "# Changelog\n\n## 1.3.0\n\n- three\n\n```markdown\n## 1.2.5\n- example only\n```\n\n"
            "- still three\n\n## 1.2.0\n\n- two\n\n## 1.1.0\n\n- one\n"
        )
        self.server.add("/raw.githubusercontent.com/o/r/main/CHANGELOG.md", text, "text/plain")
        code, output = self.notes("1.1.0", "1.3.0")
        self.assertEqual(code, 0, output)
        folder = self.staging / "release-notes" / "default"
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["1.2.0.md", "1.3.0.md", "index.md"])
        self.assertIn("## 1.2.5\n- example only\n```\n\n- still three", self.read("1.3.0"))
        self.assertNotIn("example only", self.read("1.2.0"))

    def test_extracts_the_sections_between_the_bounds(self) -> None:
        code, output = self.notes("v1.1.0", "v1.3.0")
        self.assertEqual(code, 0, output)
        self.assertEqual(
            sorted(p.name for p in (self.staging / "release-notes" / "default").iterdir()),
            ["1.2.0.md", "1.3.0.md", "index.md"],
        )
        self.assertIn("### Fixes\n\n- two", self.read("1.2.0"))
        self.assertNotIn("one", self.read("1.2.0"))
        self.assertIn("- still three", self.read("1.3.0"))
        self.assertNotIn("candidate", self.read("1.3.0"))

    def test_a_missing_bound_fails_and_names_host_and_version(self) -> None:
        for start, end, missing in (("1.0.0", "1.3.0", "1.0.0"), ("1.1.0", "1.4.0", "1.4.0")):
            with self.subTest(missing=missing):
                code, output = self.notes(start, end)
                self.assertEqual(code, 1, output)
                self.assertIn(f"version {missing} not found", output)
                self.assertIn("raw.githubusercontent.com", output)
                self.assertFalse((self.staging / "release-notes" / "default").exists())

    def test_a_version_with_no_notes_fails(self) -> None:
        self.server.add(
            "/raw.githubusercontent.com/o/r/main/CHANGELOG.md",
            "## 1.3.0\n\n## 1.2.0\n\n- two\n",
            "text/plain",
        )
        code, output = self.notes("1.2.0", "1.3.0")
        self.assertEqual(code, 1, output)
        self.assertIn("version 1.3.0 has no release notes", output)

    def test_the_url_may_name_the_upper_bound(self) -> None:
        self.server.add("/raw.githubusercontent.com/o/r/v1.3.0/CHANGELOG.md", self.TEXT, "text/plain")
        url = "https://raw.githubusercontent.com/o/r/v{to}/CHANGELOG.md"
        self.write_manifest(release_notes={"default": {**self.line, "url": url}})
        code, output = self.notes("1.2.0", "v1.3.0")
        self.assertEqual(code, 0, output)
        self.assertTrue([path for path, _ in self.server.requests if "/v1.3.0/" in path])

    def test_an_unreachable_host_fails_and_is_named(self) -> None:
        self.write_manifest(
            release_notes={"default": {**self.line, "url": "http://127.0.0.1:1/CHANGELOG.md"}}
        )
        code, output = self.notes("1.1.0", "1.3.0")
        self.assertEqual(code, 1, output)
        self.assertIn("127.0.0.1:1", output)

    def test_html_is_rejected_for_a_markdown_line(self) -> None:
        self.server.add("/raw.githubusercontent.com/o/r/main/CHANGELOG.md", "<html>", "text/html")
        code, output = self.notes("1.1.0", "1.3.0")
        self.assertEqual(code, 1, output)
        self.assertIn("'text/html'", output)


class ChangelogHtmlTest(Case):
    PATH = "/learn.chatgpt.com/docs/changelog"

    def setUp(self) -> None:
        super().setUp()
        self.server.add(self.PATH, CODEX_PAGE.read_bytes(), "text/html; charset=utf-8")
        self.npm("0.166.0", "0.176.1", "0.177.0", "0.177.1")
        self.write_manifest(
            release_notes={
                "default": {
                    "type": "changelog-html",
                    "url": "https://learn.chatgpt.com/docs/changelog",
                    "heading_regex": r"^Codex CLI (?P<version>\d+\.\d+\.\d+)$",
                    "inventory": NPM,
                }
            }
        )

    def notes(self, start: str, end: str) -> tuple[int, str]:
        return self.run_script("release-notes", "--line", "default", "--from", start, "--to", end)

    def read(self, version: str) -> str:
        return (self.staging / "release-notes" / "default" / f"{version}.md").read_text()

    def test_stages_each_entry_with_its_body_and_pr_numbers(self) -> None:
        code, output = self.notes("0.166.0", "0.177.1")
        self.assertEqual(code, 0, output)
        folder = self.staging / "release-notes" / "default"
        self.assertEqual(
            sorted(p.name for p in folder.iterdir()),
            ["0.176.1.md", "0.177.0.md", "0.177.1.md", "index.md"],
        )
        prs = lambda text: {int(n) for n in re.findall(r"#(\d+)", text)}
        self.assertEqual(prs(self.read("0.177.0").split("\n", 1)[1]), {91, 92, 93})
        self.assertEqual(prs(self.read("0.177.1").split("\n", 1)[1]), {101})
        self.assertIn("## New Features", self.read("0.177.0"))
        self.assertIn(
            "- Search installed plugins with /plugins. ([#91](https://github.com/openai/codex/pull/91), "
            "[#92](https://github.com/openai/codex/pull/92))",
            self.read("0.177.0"),
        )

    def test_link_targets_are_kept_as_markdown_links(self) -> None:
        self.assertEqual(self.notes("0.166.0", "0.177.1")[0], 0)
        self.assertIn(
            "Full Changelog: [rust-v0.176.0...rust-v0.176.1]"
            "(https://github.com/openai/codex/compare/rust-v0.176.0...rust-v0.176.1)",
            self.read("0.176.1"),
        )
        # Page links outside a release, and in-page anchors, add no link markup.
        self.assertNotIn("](#", self.read("0.177.0"))

    def test_other_entries_and_page_text_are_not_swallowed(self) -> None:
        self.assertEqual(self.notes("0.166.0", "0.177.1")[0], 0)
        folder = self.staging / "release-notes" / "default"
        for path in folder.glob("*.md"):
            text = path.read_text()
            for stray in ("#999", "app-only", "Footer text", "9.9.9"):
                self.assertNotIn(stray, text, path.name)

    def test_a_release_the_page_lacks_fails_the_window(self) -> None:
        self.npm("0.166.0", "0.176.0", "0.176.1", "0.177.0", "0.177.1")
        code, output = self.notes("0.166.0", "0.177.1")
        self.assertEqual(code, 1, output)
        self.assertIn("no release notes for 0.176.0, listed at registry.npmjs.org", output)
        self.assertFalse((self.staging / "release-notes" / "default").exists())

    def test_a_missing_bound_fails(self) -> None:
        code, output = self.notes("0.150.0", "0.177.1")
        self.assertEqual(code, 1, output)
        self.assertIn("version 0.150.0 not found at learn.chatgpt.com", output)

    def test_an_entry_without_a_body_fails(self) -> None:
        page = (
            "<ul><li><h3>Codex CLI 0.2.0</h3></li><li><h3>Codex CLI 0.1.0</h3>"
            "<p>body</p></li></ul>"
        )
        self.server.add(self.PATH, page, "text/html")
        code, output = self.notes("0.1.0", "0.2.0")
        self.assertEqual(code, 1, output)
        self.assertIn("version 0.2.0 has no release notes", output)

    def test_an_empty_release_body_fails_despite_page_chrome(self) -> None:
        entry = (
            "<li><h3>Codex CLI {v}</h3><article><pre><code>$ npm install -g @openai/codex@{v}"
            "</code></pre><details><summary>View details</summary>"
            "<div data-release-body>{body}</div></details></article></li>"
        )
        page = "<ul>{}{}</ul>".format(
            entry.format(v="0.2.0", body="  "), entry.format(v="0.1.0", body="<p>notes</p>")
        )
        self.server.add(self.PATH, page, "text/html")
        code, output = self.notes("0.1.0", "0.2.0")
        self.assertEqual(code, 1, output)
        self.assertIn("version 0.2.0 has no release notes", output)
        self.assertIn("learn.chatgpt.com", output)

    def test_only_html_is_accepted(self) -> None:
        self.server.add(self.PATH, "## Codex CLI 0.1.0", "text/markdown")
        code, output = self.notes("0.1.0", "0.2.0")
        self.assertEqual(code, 1, output)
        self.assertIn("'text/markdown'", output)


class InventoryTest(Case):
    URL = "/raw.githubusercontent.com/o/r/main/CHANGELOG.md"
    TAGS = "/api.github.com/repos/o/r/tags?per_page={}&page={}"

    def setUp(self) -> None:
        super().setUp()
        # 1.0.1 was published, but the changelog has no section the parser recognizes.
        self.server.add(self.URL, "## 1.0.2\n\n- two\n\n## 1.0.0\n\n- zero\n", "text/plain")
        self.configure(NPM)

    def configure(self, inventory) -> None:
        line = {
            "type": "changelog",
            "url": "https://raw.githubusercontent.com/o/r/main/CHANGELOG.md",
            "heading_regex": r"^## (?P<version>\d+\.\d+\.\d+)\s*$",
        }
        if inventory is not None:
            line["inventory"] = inventory
        self.write_manifest(release_notes={"default": line})

    def notes(self) -> tuple[int, str]:
        return self.run_script("release-notes", "--line", "default", "--from", "1.0.0", "--to", "1.0.2")

    def staged_notes(self) -> list[str]:
        folder = self.staging / "release-notes" / "default"
        return sorted(p.name for p in folder.iterdir()) if folder.exists() else []

    def assert_incomplete(self, *messages: str) -> None:
        code, output = self.notes()
        self.assertEqual(code, 1, output)
        for message in messages:
            self.assertIn(message, output)
        self.assertEqual(self.staged_notes(), [])

    def test_a_missing_interior_release_fails_and_names_it(self) -> None:
        self.npm("1.0.0", "1.0.1", "1.0.2")
        self.assert_incomplete("no release notes for 1.0.1", "registry.npmjs.org")

    def test_versions_outside_the_window_and_prereleases_are_ignored(self) -> None:
        self.npm("0.9.0", "1.0.0", "1.0.1-rc.1", "1.0.1-linux-x64", "1.0.2", "1.0.3", "2.0.0")
        code, output = self.notes()
        self.assertEqual(code, 0, output)
        self.assertEqual(self.staged_notes(), ["1.0.2.md", "index.md"])

    def test_the_npm_request_encodes_the_name_and_asks_for_the_short_form(self) -> None:
        self.npm("1.0.2")
        self.assertEqual(self.notes()[0], 0)
        path, headers = self.server.requests[-1]
        self.assertEqual(path, NPM_PATH)
        self.assertEqual(headers["Accept"], "application/vnd.npm.install-v1+json")

    def test_an_unreachable_inventory_fails(self) -> None:
        with mock.patch.object(ur, "NPM_REGISTRY", "http://127.0.0.1:1"):
            self.assert_incomplete("inventory unverified, window incomplete", "127.0.0.1:1")
        self.server.add(NPM_PATH, "down", "text/plain", status=500)
        self.assert_incomplete("inventory unverified, window incomplete", "registry.npmjs.org")

    def test_an_unreadable_inventory_fails(self) -> None:
        self.server.add(NPM_PATH, '{"error": "Not found"}', "application/json")
        self.assert_incomplete("inventory unverified, window incomplete")

    def test_an_inventory_without_the_upper_bound_proves_nothing(self) -> None:
        self.npm("1.0.0")
        self.assert_incomplete("registry.npmjs.org does not list 1.0.2")

    def test_github_tags_are_read_to_the_last_page(self) -> None:
        self.configure({"type": "github-tags", "repo": "o/r", "tag_prefix": "v"})
        with mock.patch.object(ur, "TAGS_PER_PAGE", 2):
            for page, names in enumerate((["v1.0.2", "v1.0.0"], ["x1.0.9", "v1.0.3-rc.1"], ["v1.0.1"]), 1):
                body = json.dumps([{"name": name} for name in names])
                self.server.add(self.TAGS.format(2, page), body, "application/json")
            self.assert_incomplete("no release notes for 1.0.1", "api.github.com")

    def test_a_blocked_tag_listing_is_unverified(self) -> None:
        self.configure({"type": "github-tags", "repo": "o/r", "tag_prefix": "v"})
        self.server.add(
            self.TAGS.format(ur.TAGS_PER_PAGE, 1), "not enabled for this session", "text/plain", 403
        )
        self.assert_incomplete("inventory unverified, window incomplete", "HTTP 403", "api.github.com")

    JSON_LIST = {
        "type": "json-list",
        "url": "https://opencode.ai/changelog.json",
        "list": "releases",
        "field": "tag",
        "tag_prefix": "v",
    }

    def json_list(self, *tags: str) -> None:
        self.configure(self.JSON_LIST)
        body = json.dumps({"releases": [{"tag": tag, "name": tag} for tag in tags]})
        self.server.add("/opencode.ai/changelog.json", body, "application/json")

    def test_a_release_the_json_list_has_and_the_notes_lack_fails(self) -> None:
        self.json_list("v1.0.2", "v1.0.1", "v1.0.0")
        self.assert_incomplete("no release notes for 1.0.1", "opencode.ai")

    def test_a_json_list_must_reach_back_to_the_start_of_the_window(self) -> None:
        # Truncated: whatever came between 1.0.0 and 1.0.2 has dropped off the end.
        self.json_list("v1.0.3", "v1.0.2")
        self.assert_incomplete(
            "inventory unverified, window incomplete", "opencode.ai does not list 1.0.0"
        )

    def test_a_json_list_ignores_prereleases_and_other_lines(self) -> None:
        self.json_list("v2.0.0", "v1.0.2", "v1.0.1-rc.1", "rust-v1.0.1", "v0.9.0", "v1.0.0")
        code, output = self.notes()
        self.assertEqual(code, 0, output)
        self.assertEqual(self.staged_notes(), ["1.0.2.md", "index.md"])

    def test_an_unreadable_json_list_is_unverified(self) -> None:
        self.configure(self.JSON_LIST)
        for body in ('[]', '{"releases": [{"name": "v1.0.2"}]}', '{"releases": [{"tag": 2}]}'):
            with self.subTest(body=body):
                self.server.add("/opencode.ai/changelog.json", body, "application/json")
                self.assert_incomplete("inventory unverified, window incomplete", "opencode.ai")

    def test_a_github_releases_line_needs_an_inventory_too(self) -> None:
        line = {"type": "github-releases", "repo": "o/r", "tag_prefix": "v"}
        self.write_manifest(release_notes={"default": line})
        code, output = self.notes()
        self.assertEqual(code, 2, output)
        self.assertIn("inventory", output)
        self.assertEqual(self.server.requests, [])

    def test_a_missing_or_invalid_inventory_is_a_manifest_error(self) -> None:
        for inventory in (
            None,
            {"type": "rss"},
            {"type": "npm"},
            {"type": "github-tags", "repo": "o/r"},
            {key: value for key, value in self.JSON_LIST.items() if key != "field"},
            {**self.JSON_LIST, "url": "http://opencode.ai/changelog.json"},
        ):
            with self.subTest(inventory=inventory):
                self.configure(inventory)
                code, output = self.notes()
                self.assertEqual(code, 2, output)
                self.assertIn("inventory", output)


class StagingTest(Case):
    def test_inside_a_git_checkout(self) -> None:
        for marker in ("directory", "file"):
            with self.subTest(marker=marker):
                repo = self.tmp / marker
                (repo / "skills" / "demo").mkdir(parents=True)
                if marker == "directory":
                    (repo / ".git").mkdir()
                else:  # a worktree has a .git file
                    (repo / ".git").write_text("gitdir: elsewhere\n")
                self.assertEqual(
                    ur.staging_dir(repo / "skills" / "demo"),
                    repo / ".agent-output" / "demo" / "_fetched",
                )

    def test_outside_a_git_checkout(self) -> None:
        skill = self.tmp / "installed" / "demo"
        skill.mkdir(parents=True)
        self.assertEqual(ur.staging_dir(skill), skill / "_fetched")

    def test_an_installed_copy_finds_its_manifest_and_stages_beside_it(self) -> None:
        url = self.server.add("/page.md", "body\n")
        skill = self.tmp / "installed" / "demo"
        (skill / "scripts").mkdir(parents=True)
        copy = skill / "scripts" / "update-references.py"
        shutil.copy2(SCRIPTS / "update_references.py", copy)
        self.write_manifest({"references/a.md": [url]})
        shutil.copy2(self.manifest, skill / "sources.json")
        result = subprocess.run(
            [sys.executable, str(copy), "fetch"],
            cwd=self.tmp,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((skill / "_fetched" / "coverage.md").is_file())
        self.assertIn("fetched", (skill / "sources.json").read_text())


class StandardLibraryTest(unittest.TestCase):
    def test_imports_only_the_standard_library(self) -> None:
        tree = ast.parse((SCRIPTS / "update_references.py").read_text(), feature_version=(3, 10))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add(node.module.split(".")[0])
        self.assertEqual(names - set(sys.stdlib_module_names), set())


if __name__ == "__main__":
    unittest.main()
