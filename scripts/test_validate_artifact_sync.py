"""Regression tests for scripts/validate_artifact_sync.py.

Each test runs the script as a subprocess inside a throwaway copy of the files it
reads, so it checks the real exit status, output, and whether any file changed.

    python -m unittest discover -s scripts -v
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
SCRIPT_NAME = "validate_artifact_sync.py"

LANE_DOC = "docs/agents/lane-topology.md"
INDEX_DOC = "docs/agents/index.md"
LANE_CANONICAL = "agents/lane-topology/opencode/conductor.md"
LANE_MIRROR = "agents/lane-topology/copilot/conductor.agent.md"
LANE_HARNESS = "harness/opencode-lane/opencode.jsonc"
UPDATER = "scripts/update-references.py"
CODEX = "skills/client-config-codex"
OPENCODE_CREATOR = "skills/agent-creator-opencode"
STANDARD = ".agents/skills/skill-family-standards/standard.yaml"


def build_template(dest: Path) -> None:
    """Copy just the files the validator reads."""
    for rel in ("agents", "harness/opencode", "harness/opencode-lane", "docs/agents", "docs/skills"):
        shutil.copytree(REPO / rel, dest / rel)
    shutil.copytree(
        REPO / "skills", dest / "skills", ignore=shutil.ignore_patterns("__pycache__", ".agent-output")
    )
    (dest / STANDARD).parent.mkdir(parents=True)
    shutil.copy2(REPO / STANDARD, dest / STANDARD)
    for rel in ("mkdocs.yml", "cerebro-catalog.yaml"):
        shutil.copy2(REPO / rel, dest / rel)
    (dest / "scripts").mkdir()
    for name in (SCRIPT_NAME, "update_references.py"):
        shutil.copy2(REPO / "scripts" / name, dest / "scripts" / name)


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


class ValidatorTest(unittest.TestCase):
    template: Path
    _template_dir: tempfile.TemporaryDirectory

    @classmethod
    def setUpClass(cls) -> None:
        cls._template_dir = tempfile.TemporaryDirectory()
        cls.template = Path(cls._template_dir.name)
        build_template(cls.template)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._template_dir.cleanup()

    def setUp(self) -> None:
        self._work = tempfile.TemporaryDirectory()
        self.addCleanup(self._work.cleanup)
        self.root = Path(self._work.name) / "repo"
        shutil.copytree(self.template, self.root)

    # -- helpers ------------------------------------------------------------

    def load_module(self):
        sys.path.insert(0, str(REPO / "scripts"))
        try:
            import validate_artifact_sync as module
        finally:
            sys.path.remove(str(REPO / "scripts"))
        return module

    def run_validator(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.root / "scripts" / SCRIPT_NAME), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

    def read(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def write(self, rel: str, text: str) -> None:
        (self.root / rel).write_text(text, encoding="utf-8")

    def edit_frontmatter(self, rel: str, change) -> None:
        text = self.read(rel)
        match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
        data = yaml.safe_load(match.group(1))
        change(data)
        dumped = yaml.safe_dump(data, sort_keys=False, width=10_000)
        self.write(rel, f"---\n{dumped}---\n{text[match.end():]}")

    def assert_fails_cleanly(self, result: subprocess.CompletedProcess[str]) -> None:
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, output)
        self.assertNotIn("Traceback", output)
        self.assertIn("FAILED", result.stdout)

    def assert_write_changes_nothing(self, *, expect_fail: bool = True) -> subprocess.CompletedProcess[str]:
        before = snapshot(self.root)
        result = self.run_validator("--write")
        self.assertEqual(snapshot(self.root), before, "--write changed files")
        if expect_fail:
            self.assert_fails_cleanly(result)
        return result

    # -- baseline -----------------------------------------------------------

    def test_clean_repo_passes(self) -> None:
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("all clean", result.stdout)

    def test_runs_through_a_symlinked_path(self) -> None:
        link = self.root.parent / "linked"
        os.symlink(self.root, link)
        result = subprocess.run(
            [sys.executable, str(link / "scripts" / SCRIPT_NAME)],
            cwd=link,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    # -- 1. write mode must not change docs when inputs are invalid ----------

    def test_write_refuses_when_canonical_roster_is_missing(self) -> None:
        shutil.rmtree(self.root / "agents/lane-topology/opencode")
        self.assert_write_changes_nothing()

    def test_write_writes_nothing_when_a_later_section_fails(self) -> None:
        # Stale generated block (fixable) plus a skills coverage failure (not fixable by --write).
        self.write(LANE_DOC, self.read(LANE_DOC).replace("| Model | Role |", "| Model | Job |"))
        index = self.read("docs/skills/index.md")
        self.write("docs/skills/index.md", index.replace("tree/main/skills/google-style-docs", "tree/main/skills/zzz"))
        self.assert_write_changes_nothing()

    def test_write_refreshes_stale_blocks_and_is_idempotent(self) -> None:
        self.write(LANE_DOC, self.read(LANE_DOC).replace("| Model | Role |", "| Model | Job |"))
        self.write(INDEX_DOC, self.read(INDEX_DOC).replace("| Agent | Role |", "| Agent | Job |"))
        self.assertEqual(self.run_validator().returncode, 1)

        result = self.run_validator("--write")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.run_validator().returncode, 0)
        self.assertIn("## What Problem Does This Solve?", self.read(LANE_DOC))

        refreshed = snapshot(self.root)
        self.assertEqual(self.run_validator("--write").returncode, 0)
        self.assertEqual(snapshot(self.root), refreshed)

    def test_edited_install_line_fails_and_write_restores_it(self) -> None:
        line = 'cp "$HOME/src/ai-dev/agents/lane-topology/copilot/conductor.agent.md" "$lane_copilot_agents_dir/"'
        self.assertIn(line, self.read(LANE_DOC))
        self.write(LANE_DOC, self.read(LANE_DOC).replace(line, line.replace("conductor", "wrong")))
        self.assertEqual(self.run_validator().returncode, 1)
        self.assertEqual(self.run_validator("--write").returncode, 0)
        self.assertIn(line, self.read(LANE_DOC))

    def test_lane_install_uses_active_copilot_config_directory(self) -> None:
        doc = self.read(LANE_DOC)
        self.assertIn('lane_copilot_agents_dir="${COPILOT_HOME:-$HOME/.copilot}/agents"', doc)
        self.assertIn('mkdir -p "$lane_copilot_agents_dir"', doc)
        copies = re.findall(r'^cp .*lane-topology/copilot/.*$', doc, re.M)
        self.assertEqual(len(copies), 9)
        self.assertTrue(all(line.endswith(' "$lane_copilot_agents_dir/"') for line in copies))

    def test_new_topology_agent_appears_in_roster_and_install_blocks(self) -> None:
        shutil.copy2(self.root / LANE_CANONICAL, self.root / "agents/lane-topology/opencode/zeta.md")
        shutil.copy2(self.root / LANE_MIRROR, self.root / "agents/lane-topology/copilot/zeta.agent.md")
        self.assertEqual(self.run_validator().returncode, 1)
        self.assertEqual(self.run_validator("--write").returncode, 0)
        doc = self.read(LANE_DOC)
        self.assertIn("lane-topology/copilot/zeta.agent.md", doc)
        self.assertIn("[zeta.md]", doc)
        self.assertRegex(doc, r"# Install all \d+ agents")
        self.assertEqual(self.run_validator().returncode, 0)

    def test_write_refuses_a_page_edited_after_validation(self) -> None:
        module = self.load_module()
        page = self.root / "page.md"
        page.write_text("validated\n")
        pending = {page: ("validated\n", "regenerated\n")}
        page.write_text("edited by someone else\n")
        errors = module.flush_writes(pending)
        self.assertEqual(len(errors), 1, errors)
        self.assertEqual(page.read_text(), "edited by someone else\n")

    def test_failed_write_restores_pages_already_written(self) -> None:
        module = self.load_module()
        first, second = self.root / "first.md", self.root / "second.md"
        first.write_text("one\n")
        second.write_text("two\n")
        second.chmod(0o444)
        self.addCleanup(second.chmod, 0o644)
        if os.access(second, os.W_OK):
            self.skipTest("file permissions are not enforced for this user")
        pending = {first: ("one\n", "ONE\n"), second: ("two\n", "TWO\n")}
        errors = module.flush_writes(pending)
        self.assertTrue(errors)
        self.assertEqual(first.read_text(), "one\n")
        self.assertEqual(second.read_text(), "two\n")

    def test_page_truncated_by_a_failing_write_is_restored(self) -> None:
        module = self.load_module()
        page = self.root / "page.md"
        page.write_text("before\n")
        real_write = Path.write_text

        def truncate_then_fail(path, data, *args, **kwargs):
            if path == page and data == "after\n":
                real_write(path, "", *args, **kwargs)
                raise OSError("disk full")
            return real_write(path, data, *args, **kwargs)

        with unittest.mock.patch.object(Path, "write_text", truncate_then_fail):
            errors = module.flush_writes({page: ("before\n", "after\n")})
        self.assertTrue(errors)
        self.assertEqual(page.read_text(), "before\n")

    def test_page_deleted_after_validation_is_reported_not_raised(self) -> None:
        module = self.load_module()
        page = self.root / "gone.md"
        errors = module.flush_writes({page: ("x\n", "y\n")})
        self.assertEqual(len(errors), 1, errors)

    # -- 2. unexpected YAML shapes -------------------------------------------

    def test_list_frontmatter_is_reported_not_a_traceback(self) -> None:
        self.write(LANE_CANONICAL, "---\n- list-instead-of-mapping\n---\nBody\n")
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn("conductor.md", result.stdout)
        self.assert_write_changes_nothing()

    def test_null_skill_id_in_catalog_is_reported(self) -> None:
        catalog = yaml.safe_load(self.read("cerebro-catalog.yaml"))
        next(a for a in catalog["artifacts"] if a.get("type") == "skill")["id"] = None
        self.write("cerebro-catalog.yaml", yaml.safe_dump(catalog, sort_keys=False))
        self.assert_fails_cleanly(self.run_validator())
        self.assert_write_changes_nothing()

    def test_catalog_that_is_not_a_mapping_is_reported(self) -> None:
        self.write("cerebro-catalog.yaml", "- just\n- a list\n")
        self.assert_fails_cleanly(self.run_validator())

    # -- 3. harness default_agent must come from the active top-level key ----

    def test_commented_default_agent_does_not_shadow_the_active_value(self) -> None:
        self.write(LANE_HARNESS, '{\n  // "default_agent": "conductor",\n  "default_agent": "does-not-exist"\n}\n')
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn("does-not-exist", result.stdout)

    def test_nested_default_agent_does_not_satisfy_the_top_level_setting(self) -> None:
        self.write(LANE_HARNESS, '{\n  "agent": { "default_agent": "conductor" }\n}\n')
        self.assert_fails_cleanly(self.run_validator())

    def test_malformed_jsonc_is_reported(self) -> None:
        self.write(LANE_HARNESS, '{\n  "default_agent": "conductor"\n')
        self.assert_fails_cleanly(self.run_validator())

    def test_non_string_default_agent_is_reported(self) -> None:
        self.write(LANE_HARNESS, '{ "default_agent": 7 }\n')
        self.assert_fails_cleanly(self.run_validator())

    def test_non_standard_json_constants_are_rejected(self) -> None:
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                self.write(
                    LANE_HARNESS,
                    '{ "default_agent": "conductor", "limit": %s }\n' % constant,
                )
                result = self.run_validator()
                self.assert_fails_cleanly(result)
                self.assertIn(constant, result.stdout)

    def test_block_comment_cannot_join_two_halves_of_a_token(self) -> None:
        self.write(
            LANE_HARNESS,
            '{ "default_agent": "conductor", "limit": tru/*note*/e }\n',
        )
        self.assert_fails_cleanly(self.run_validator())

    def test_jsonc_comments_urls_and_trailing_commas_still_parse(self) -> None:
        self.write(
            LANE_HARNESS,
            '{\n  "$schema": "https://example.test/a//b", // trailing note\n'
            '  /* block */ "default_agent": "conductor",\n  "list": [1, 2,],\n}\n',
        )
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    # -- 4. marker structure --------------------------------------------------

    def test_nested_blocks_fail_and_write_changes_nothing(self) -> None:
        def marker(name: str, edge: str) -> str:
            return f"<!-- artifact-sync:{name}:{edge} -->"

        text = self.read(LANE_DOC)
        for edge in ("start", "end"):
            text = text.replace(marker("install", edge), "")
        text = text.replace(marker("roster", "start"), marker("install", "start") + marker("roster", "start"))
        text = text.replace(marker("roster", "end"), marker("roster", "end") + marker("install", "end"))
        self.write(LANE_DOC, text)
        self.assert_fails_cleanly(self.run_validator())
        self.assert_write_changes_nothing()

    def test_duplicate_block_with_different_content_fails(self) -> None:
        stale = "\n<!-- artifact-sync:roster:start -->\nSTALE DUPLICATE\n<!-- artifact-sync:roster:end -->\n"
        self.write(LANE_DOC, self.read(LANE_DOC) + stale)
        self.assert_fails_cleanly(self.run_validator())
        self.assert_write_changes_nothing()

    def test_duplicate_block_with_identical_content_fails(self) -> None:
        text = self.read(LANE_DOC)
        block = re.search(
            r"<!-- artifact-sync:roster:start -->.*?<!-- artifact-sync:roster:end -->", text, re.DOTALL
        ).group(0)
        self.write(LANE_DOC, text + "\n" + block + "\n")
        self.assert_fails_cleanly(self.run_validator())

    def test_reversed_markers_fail(self) -> None:
        text = self.read(LANE_DOC)
        swapped = text.replace("roster:start", "roster:TMP").replace("roster:end", "roster:start").replace("roster:TMP", "roster:end")
        self.write(LANE_DOC, swapped)
        self.assert_fails_cleanly(self.run_validator())
        self.assert_write_changes_nothing()

    def test_missing_end_marker_fails(self) -> None:
        self.write(LANE_DOC, self.read(LANE_DOC).replace("<!-- artifact-sync:install:end -->", ""))
        self.assert_fails_cleanly(self.run_validator())
        self.assert_write_changes_nothing()

    def test_write_preserves_text_outside_the_block(self) -> None:
        text = self.read(LANE_DOC)
        self.write(LANE_DOC, text.replace("| Model | Role |", "| Model | Job |"))
        self.assertEqual(self.run_validator("--write").returncode, 0)
        self.assertEqual(self.read(LANE_DOC), text)

    # -- 5. skill overview pages and navigation -------------------------------

    def test_missing_overview_page_fails(self) -> None:
        (self.root / "docs/skills/git-commit-messages.md").unlink()
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn("git-commit-messages", result.stdout)

    def test_overview_page_missing_from_nav_fails(self) -> None:
        lines = self.read("mkdocs.yml").splitlines(keepends=True)
        kept = [line for line in lines if "skills/git-commit-messages.md" not in line]
        self.assertLess(len(kept), len(lines))
        self.write("mkdocs.yml", "".join(kept))
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn("git-commit-messages", result.stdout)

    def test_mkdocs_custom_yaml_tags_are_tolerated(self) -> None:
        self.write("mkdocs.yml", self.read("mkdocs.yml") + "\nextra_probe: !!python/name:material.extensions.emoji.twemoji\n")
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    # -- 6. descriptions -------------------------------------------------------

    def assert_description_rejected(self) -> None:
        # Refresh the generated blocks first, as the review's reproduction does, so a
        # stale block cannot be what makes the check fail.
        self.run_validator("--write")
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn("description", result.stdout)

    def test_topology_agent_without_a_description_fails_even_when_mirrors_match(self) -> None:
        for rel in (LANE_CANONICAL, LANE_MIRROR):
            self.edit_frontmatter(rel, lambda data: data.pop("description"))
        self.assert_description_rejected()

    def test_whitespace_only_description_fails(self) -> None:
        for rel in (LANE_CANONICAL, LANE_MIRROR):
            self.edit_frontmatter(rel, lambda data: data.update(description="   "))
        self.assert_description_rejected()

    def test_non_string_specialist_description_fails(self) -> None:
        self.edit_frontmatter("agents/code-reviewer.agent.md", lambda data: data.update(description=["a", "b"]))
        self.assert_description_rejected()

    def test_valid_description_generates_a_first_sentence_role(self) -> None:
        for rel in (LANE_CANONICAL, LANE_MIRROR):
            self.edit_frontmatter(rel, lambda data: data.update(description="Routes work. Never writes code."))
        self.assertEqual(self.run_validator("--write").returncode, 0)
        self.assertIn("| Routes work |", self.read(LANE_DOC))
        self.assertEqual(self.run_validator().returncode, 0)

    # -- 7. source manifests, script copies and the self-update block ----------

    def edit_manifest(self, change) -> None:
        data = json.loads(self.read(f"{CODEX}/sources.json"))
        change(data)
        self.write(f"{CODEX}/sources.json", json.dumps(data, indent=2) + "\n")

    def assert_fails_with(self, message: str) -> None:
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn(message, result.stdout)

    def test_mismatched_script_copy_fails(self) -> None:
        path = self.root / CODEX / UPDATER
        path.write_bytes(path.read_bytes() + b"\n# local edit\n")
        self.assert_fails_with("differs from scripts/update_references.py")

    def test_missing_script_copy_fails(self) -> None:
        (self.root / CODEX / UPDATER).unlink()
        self.assert_fails_with("differs from scripts/update_references.py")

    def test_unmapped_reference_fails(self) -> None:
        self.write(f"{CODEX}/references/extra.md", "# Extra\n")
        self.assert_fails_with("unmapped reference files: references/extra.md")

    def test_authored_reference_with_a_reason_passes(self) -> None:
        self.write(f"{CODEX}/references/extra.md", "# Extra\n")
        self.edit_manifest(lambda d: d["authored"].update({"references/extra.md": "Written here."}))
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_reference_both_mapped_and_authored_fails(self) -> None:
        self.edit_manifest(lambda d: d["authored"].update({"references/mcp.md": "Why."}))
        self.assert_fails_with("both mapped and authored")

    def test_mapped_reference_that_does_not_exist_fails(self) -> None:
        (self.root / CODEX / "references/mcp.md").unlink()
        self.assert_fails_with("do not exist: references/mcp.md")

    def test_orphaned_state_fails(self) -> None:
        record = {"sha256": "0" * 64, "on": "2026-12-20"}
        self.edit_manifest(lambda d: d.update(state={"https://example.test/gone": {"fetched": record}}))
        self.assert_fails_with("state for a URL it does not use")

    def test_state_for_a_used_url_passes(self) -> None:
        record = {"sha256": "0" * 64, "on": "2026-12-20"}
        mapping = {**record, "covers_sha256": "1" * 64}

        def add(data) -> None:
            url = data["references"]["references/mcp.md"]["urls"][0]
            data["state"] = {
                data["index"]: {"fetched": record, "reconciled": {"index": record}},
                url: {"fetched": record, "reconciled": {"references/mcp.md": mapping}},
            }

        self.edit_manifest(add)
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_reconciled_entry_for_a_removed_mapping_fails(self) -> None:
        mapping = {"sha256": "0" * 64, "covers_sha256": "1" * 64, "on": "2026-12-20"}
        for key in ("references/hooks.md", "index"):
            with self.subTest(key=key):
                record = {"sha256": "0" * 64, "on": "2026-12-20"} if key == "index" else mapping
                self.edit_manifest(
                    lambda d: d.update(
                        state={
                            d["references"]["references/mcp.md"]["urls"][0]: {
                                "reconciled": {key: record}
                            }
                        }
                    )
                )
                self.assert_fails_with("not a current mapping; delete it")

    def test_old_reconciled_shape_fails(self) -> None:
        record = {"sha256": "0" * 64, "on": "2026-12-20"}
        self.edit_manifest(lambda d: d.update(state={d["index"]: {"reconciled": record}}))
        self.assert_fails_with("is not a fetched or reconciled record")

    def test_leftover_assets_manifest_fails(self) -> None:
        (self.root / CODEX / "assets").mkdir()
        self.write(f"{CODEX}/assets/sources.json", "{}\n")
        self.assert_fails_with("assets/sources.json is left over")

    def test_client_config_skill_without_a_manifest_fails(self) -> None:
        (self.root / CODEX / "sources.json").unlink()
        self.assert_fails_with("client-config-codex has no sources.json")

    def test_invalid_schema_fails(self) -> None:
        changes = {
            "schema_version": lambda d: d.update(schema_version=2),
            "keys do not match": lambda d: d.update(_comment="extra"),
            "needs a type": lambda d: d["release_notes"]["default"].update(type="rss"),
            "'version' group": lambda d: d["release_notes"]["default"].update(heading_regex="^x$"),
            "needs a covers text": lambda d: d["references"]["references/mcp.md"].pop("covers"),
        }
        original = self.read(f"{CODEX}/sources.json")
        for message, change in changes.items():
            with self.subTest(message=message):
                self.write(f"{CODEX}/sources.json", original)
                self.edit_manifest(change)
                self.assert_fails_with(message)

    def test_changelog_line_needs_a_valid_inventory(self) -> None:
        changes = {
            "needs exactly heading_regex, inventory, type, url": lambda line: line.pop("inventory"),
            "inventory needs a type": lambda line: line.update(inventory={"type": "rss"}),
            "inventory needs exactly package, type": lambda line: line.update(inventory={"type": "npm"}),
            "inventory needs exactly repo, tag_prefix, type": lambda line: line.update(
                inventory={"type": "github-tags", "repo": "o/r", "tag_prefix": ""}
            ),
            "inventory needs exactly field, list, tag_prefix, type, url": lambda line: line.update(
                inventory={"type": "json-list", "url": "https://opencode.ai/changelog.json"}
            ),
            "inventory.url must be an https URL": lambda line: line.update(
                inventory={
                    "type": "json-list",
                    "url": "http://opencode.ai/changelog.json",
                    "list": "releases",
                    "field": "tag",
                    "tag_prefix": "v",
                }
            ),
        }
        original = self.read(f"{CODEX}/sources.json")
        for message, change in changes.items():
            with self.subTest(message=message):
                self.write(f"{CODEX}/sources.json", original)
                self.edit_manifest(lambda d: change(d["release_notes"]["default"]))
                self.assert_fails_with(message)

    def test_github_releases_line_needs_an_inventory(self) -> None:
        rel = "skills/client-config-opencode/sources.json"
        data = json.loads(self.read(rel))
        self.assertEqual(data["release_notes"]["v1"]["type"], "github-releases")
        del data["release_notes"]["v1"]["inventory"]
        self.write(rel, json.dumps(data, indent=2) + "\n")
        self.assert_fails_with("release_notes.v1.inventory needs a type")

    def test_unparsable_manifest_is_reported_not_a_traceback(self) -> None:
        self.write(f"{CODEX}/sources.json", "{")
        self.assert_fails_with("cannot be read")

    def test_drift_in_the_self_update_block_fails(self) -> None:
        text = self.read(f"{CODEX}/SKILL.md")
        self.assertIn("It must exit 0.", text)
        self.write(f"{CODEX}/SKILL.md", text.replace("It must exit 0.", "It should exit 0.", 1))
        self.assert_fails_with("client-config-codex/SKILL.md self-update block differs")

    def test_missing_self_update_marker_fails(self) -> None:
        text = self.read(f"{CODEX}/SKILL.md")
        self.write(f"{CODEX}/SKILL.md", text.replace("<!-- self-update:end -->", ""))
        self.assert_fails_with("self-update start marker")

    def test_missing_client_specific_checks_fails(self) -> None:
        text = self.read(f"{CODEX}/SKILL.md")
        self.write(f"{CODEX}/SKILL.md", text.replace("### Client-specific checks", "### Other"))
        self.assert_fails_with("no 'Client-specific checks' section")

    # -- 8. the same checks for every skill that has a manifest ---------------

    def test_agent_creator_skills_are_copied_with_their_manifests(self) -> None:
        for client in ("claudecode", "codex", "copilot", "opencode"):
            self.assertTrue((self.root / f"skills/agent-creator-{client}/sources.json").is_file(), client)

    def test_agent_creator_unmapped_nested_reference_fails(self) -> None:
        self.write(f"{OPENCODE_CREATOR}/references/v2/extra.md", "# Extra\n")
        self.assert_fails_with("unmapped reference files: references/v2/extra.md")

    def test_agent_creator_mismatched_script_copy_fails(self) -> None:
        path = self.root / OPENCODE_CREATOR / UPDATER
        path.write_bytes(path.read_bytes() + b"\n# local edit\n")
        self.assert_fails_with(f"{OPENCODE_CREATOR}/{UPDATER} differs from scripts/update_references.py")

    def test_agent_creator_self_update_block_drift_fails(self) -> None:
        text = self.read(f"{OPENCODE_CREATOR}/SKILL.md")
        self.assertIn("It must exit 0.", text)
        self.write(f"{OPENCODE_CREATOR}/SKILL.md", text.replace("It must exit 0.", "It may exit 0.", 1))
        self.assert_fails_with(f"{OPENCODE_CREATOR}/SKILL.md self-update block differs")

    def test_agent_creator_without_self_update_block_fails(self) -> None:
        text = self.read(f"{OPENCODE_CREATOR}/SKILL.md")
        self.write(f"{OPENCODE_CREATOR}/SKILL.md", text.split("## Self-update procedure")[0])
        self.assert_fails_with(f"{OPENCODE_CREATOR}/SKILL.md needs one self-update start marker")

    def test_agent_creator_without_client_specific_checks_fails(self) -> None:
        text = self.read(f"{OPENCODE_CREATOR}/SKILL.md")
        self.write(f"{OPENCODE_CREATOR}/SKILL.md", text.replace("### Client-specific checks", "### Other"))
        self.assert_fails_with(f"{OPENCODE_CREATOR}/SKILL.md has no 'Client-specific checks' section")

    def test_any_skill_with_a_manifest_gets_every_check(self) -> None:
        skill = "skills/git-commit-messages"
        manifest = {
            "schema_version": 1,
            "index": "https://example.test/llms.txt",
            "release_notes": {},
            "references": {},
            "authored": {},
        }
        self.write(f"{skill}/sources.json", json.dumps(manifest) + "\n")
        result = self.run_validator()
        self.assert_fails_cleanly(result)
        self.assertIn(f"{skill}/{UPDATER} differs from scripts/update_references.py", result.stdout)
        self.assertIn(f"{skill}/SKILL.md needs one self-update start marker", result.stdout)


DEMO = "client-config-demo"
OTHER = "client-config-other"
TOPICS = (
    "config-schema", "permissions", "hooks", "mcp",
    "skills", "agents-plugins", "instructions", "cli-commands",
)
DEMO_SKILL_MD = """---
name: {name}
description: Manage Demo configuration files.
license: MIT
---

# Demo Configuration Manager

Basis: Demo 1.2.3, last verified 2026-01-02.

## Config file map

Demo keeps every user setting in one TOML file under the home directory of the user.

## Workflow

Read the file, then edit it.

## Task → Reference map

Load one reference.

## Common quick operations

```bash
# List the configured servers
demo mcp list
```

## Scripts

Three scripts.

## Self-update procedure

Fetch, then reconcile.

## Safety rules

Ask first.
"""
DEMO_README = """# Demo Configuration Manager

A skill for Demo settings. Its history is in [CHANGELOG.md](CHANGELOG.md).

> [!NOTE]
> **Demo version:** verified against [Demo 1.2.3](https://example.test/v1.2.3) (released 2026-01-01; last verified 2026-01-02)
> The binary was not run.

## Overview

It covers Demo settings.

## Scripts

Three scripts.

## Official Documentation

<https://example.test/docs/a-page-with-a-long-address-that-is-not-a-sentence.md>
"""


class StandardTest(unittest.TestCase):
    """The family checks against a small synthetic family that uses the real outlines."""

    def setUp(self) -> None:
        self._work = tempfile.TemporaryDirectory()
        self.addCleanup(self._work.cleanup)
        self.root = Path(self._work.name)
        real = yaml.safe_load((REPO / STANDARD).read_text(encoding="utf-8"))
        family = real["families"]["client-config"]
        family.update(enforced=True, skills=[DEMO, OTHER])
        mapping = {
            "topics": {topic: f"references/{topic}.md" for topic in TOPICS},
            "scripts": {role: f"scripts/{role}.py" for role in family["script_roles"]},
        }
        self.standard = {
            "version": 1,
            "common": real["common"],
            "families": {"client-config": family},
            "skills": {DEMO: mapping, OTHER: json.loads(json.dumps(mapping))},
            "exceptions": [],
        }
        self.save_standard()
        for name in (DEMO, OTHER):
            files = {
                "SKILL.md": DEMO_SKILL_MD.format(name=name),
                "README.md": DEMO_README,
                "CHANGELOG.md": "# Changelog\n",
                "sources.json": "{}\n",
                "evals/evals.json": "[]\n",
                **{f"references/{topic}.md": f"# {topic}\n\n## Keys\n" for topic in TOPICS},
                **{f"scripts/{role}.py": "" for role in family["script_roles"]},
            }
            for rel, content in files.items():
                self.write(f"skills/{name}/{rel}", content)

    # -- helpers ------------------------------------------------------------

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def edit(self, rel: str, old: str, new: str) -> None:
        text = (self.root / rel).read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.write(rel, text.replace(old, new, 1))

    def save_standard(self) -> None:
        self.write(STANDARD, yaml.safe_dump(self.standard, sort_keys=False, allow_unicode=True))

    def except_for(self, skill: str, requirement: str, **kind) -> None:
        self.standard["exceptions"].append({"skill": skill, "requirement": requirement, **kind})
        self.save_standard()

    def validate(self) -> tuple[list[str], list[str]]:
        """(failures, notes) from the standard checks alone."""
        driver = (
            "import json, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]);"
            "import validate_artifact_sync as v; v.ROOT = Path(sys.argv[2]);"
            "v.validate_standards(); print(json.dumps([v.failures, v.notes]))"
        )
        result = subprocess.run(
            [sys.executable, "-c", driver, str(REPO / "scripts"), str(self.root)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        failures, notes = json.loads(result.stdout)
        return failures, notes

    def assert_passes(self) -> list[str]:
        failures, notes = self.validate()
        self.assertEqual(failures, [])
        return notes

    def assert_fails_with(self, *fragments: str) -> None:
        failures, _ = self.validate()
        for fragment in fragments:
            self.assertTrue(any(fragment in f for f in failures), f"{fragment!r} not in {failures}")

    # -- outlines -----------------------------------------------------------

    def test_conforming_skill_passes(self) -> None:
        self.assertEqual(self.assert_passes(), [])

    def test_missing_heading_fails(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "## Workflow\n", "Steps.\n")
        self.assert_fails_with(f"skills/{DEMO}/SKILL.md is missing heading:Workflow")

    def test_near_miss_heading_fails(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "## Config file map", "## Config files map")
        self.assert_fails_with("is missing heading:Config [Ff]ile [Mm]ap")

    def test_out_of_order_heading_fails(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "## Workflow\n", "")
        self.edit(f"skills/{DEMO}/SKILL.md", "## Safety rules\n", "## Safety rules\n\n## Workflow\n")
        self.assert_fails_with("out of order")

    def test_extra_heading_between_required_ones_passes(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "## Workflow\n", "## Demo only step\n\nx\n\n## Workflow\n")
        self.assert_passes()

    def test_hash_line_in_a_code_fence_is_not_a_heading(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "## Safety rules\n", "```bash\n## Safety rules\n```\n")
        self.assert_fails_with("is missing heading:Safety rules")

    def test_missing_readme_section_fails(self) -> None:
        self.edit(f"skills/{DEMO}/README.md", "## Scripts\n", "Scripts.\n")
        self.assert_fails_with("README.md is missing readme-heading:Scripts")

    # -- version basis ------------------------------------------------------

    def test_malformed_banner_fails(self) -> None:
        self.edit(f"skills/{DEMO}/README.md", "(released 2026-01-01; ", "(")
        self.assert_fails_with(f"skills/{DEMO}/README.md version banner is malformed")

    def test_banner_disagreeing_with_basis_fails(self) -> None:
        self.edit(f"skills/{DEMO}/SKILL.md", "Basis: Demo 1.2.3", "Basis: Demo 1.2.4")
        self.assert_fails_with("Basis lines disagree with the README banner")

    def test_two_release_lines_agree(self) -> None:
        self.edit(
            f"skills/{DEMO}/README.md",
            "last verified 2026-01-02)\n",
            "last verified 2026-01-02)\n> and verified against [Demo 0.9.0](https://example.test/v0.9.0)"
            " (released 2025-01-01; last verified 2026-01-02)\n",
        )
        self.assert_fails_with("Basis lines disagree")
        self.edit(
            f"skills/{DEMO}/SKILL.md",
            "Basis: Demo 1.2.3, last verified 2026-01-02.\n",
            "Basis: Demo 1.2.3, last verified 2026-01-02.\n\nBasis: Demo 0.9.0, last verified 2026-01-02.\n",
        )
        self.assert_passes()

    def test_reference_basis_is_allowed_only_when_older(self) -> None:
        rel = f"skills/{DEMO}/references/hooks.md"
        self.write(rel, "# hooks\n\n> Basis: Demo 1.1.0, last verified 2026-01-02.\n\n## Keys\n")
        self.assert_passes()
        self.write(rel, "# hooks\n\n> Basis: Demo 1.2.3, last verified 2026-01-02.\n\n## Keys\n")
        self.assert_fails_with("not older than the skill's")
        self.write(rel, "# hooks\n\nBasis: Demo 1.1.0.\n\n## Keys\n")
        self.assert_fails_with("basis line must be")

    def test_verification_note_fails(self) -> None:
        cases = {
            "SKILL.md": ("Ask first.", "Ask first. Verified in 1.2.3."),
            "references/hooks.md": ("# hooks\n", "# hooks\n\nChecked against the source.\n"),
            "references/mcp.md": ("## Keys\n", "## Keys\n\n```bash\ndemo mcp  # not tested\n```\n"),
        }
        for rel, (old, new) in cases.items():
            self.edit(f"skills/{DEMO}/{rel}", old, new)
            with self.subTest(rel=rel):
                self.assert_fails_with("verification note")

    def test_claim_label_in_a_reference_body_passes(self) -> None:
        self.edit(
            f"skills/{DEMO}/references/hooks.md",
            "## Keys\n",
            "## Keys\n\nOn by default (release notes only: 1.2.0; not in the docs as of 2026-01-02).\n",
        )
        self.assert_passes()

    def test_comment_of_121_characters_fails(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        self.edit(rel, "# List the configured servers", "# " + "a" * 118)
        self.assert_passes()
        self.edit(rel, "# " + "a" * 118, "# " + "a" * 119)
        self.assert_fails_with("code comment of 121 characters")

    def test_a_toml_literal_ending_in_a_backslash_does_not_hide_a_comment(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()

        def with_comment(length: int) -> str:
            code = "path = 'C:\\' " + "#" + "a" * (length - 1)
            return text + "\n```toml\n" + code + "\n```\n"

        self.write(rel, with_comment(120))
        self.assert_passes()
        self.write(rel, with_comment(121))
        self.assert_fails_with("code comment of 121 characters")

    def test_attached_toml_comment_of_121_characters_fails(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()

        def with_comment(length: int) -> str:
            return text + "\n```toml\nsnapshots = false#" + "a" * (length - 1) + "\n```\n"

        self.write(rel, with_comment(120))
        self.assert_passes()
        self.write(rel, with_comment(121))
        self.assert_fails_with("code comment of 121 characters")

    def test_attached_python_and_jsonc_comments_count(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()
        cases = {
            "python": 'prefix_rule(pattern=["git"], decision="allow")#',
            "jsonc": '{"snapshots"://',
        }
        for language, code in cases.items():
            with self.subTest(language=language):
                marker = "#" if language == "python" else "//"

                def with_comment(length: int) -> str:
                    body = code + "a" * (length - len(marker))
                    return text + f"\n```{language}\n{body}\n```\n"

                self.write(rel, with_comment(120))
                self.assert_passes()
                self.write(rel, with_comment(121))
                self.assert_fails_with("code comment of 121 characters")

    def test_hash_lines_inside_multiline_strings_are_not_comments(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()
        long_line = "# " + "a" * 130
        for language, opener in (("toml", 'prompt = """'), ("toml", "prompt = '''"), ("python", 'PROMPT = """')):
            closer = opener[-3:]
            with self.subTest(language=language, quote=closer):
                block = f"\n```{language}\n{opener}\n{long_line}\n{closer}\n```\n"
                self.write(rel, text + block)
                self.assert_passes()
                # Code after the closing delimiter is checked again.
                block = f"\n```{language}\n{opener}\ntext\n{closer}  #" + "a" * 120 + "\n```\n"
                self.write(rel, text + block)
                self.assert_fails_with("code comment of 121 characters")

    def test_a_single_line_triple_quoted_value_is_not_a_comment(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()
        value = "prompt = \'\'\'Don\'t use # " + "a" * 130 + "\'\'\'"
        self.write(rel, text + f"\n```toml\n{value}\n```\n")
        self.assert_passes()
        self.write(rel, text + f"\n```toml\n{value}  #" + "a" * 120 + "\n```\n")
        self.assert_fails_with("code comment of 121 characters")

    def test_quoted_examples_inside_a_comment_count_in_full(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()
        comment = (
            '# Example prompt: """Keep configuration changes targeted and ask before replacing '
            'existing settings. """ Do not remove user preferences.'
        )
        self.assertEqual(len(comment), 136)
        for language in ("python", "toml"):
            with self.subTest(language=language):
                self.write(rel, text + f"\n```{language}\nx = 1  {comment}\n```\n")
                self.assert_fails_with("code comment of 136 characters")

    def test_an_escaped_triple_quote_does_not_close_the_string(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()
        long_line = "# " + "a" * 130
        for language in ("toml", "python"):
            with self.subTest(language=language):
                block = f'\n```{language}\nx = """say \\""" here\n{long_line}\n"""\n```\n'
                self.write(rel, text + block)
                self.assert_passes()

    def test_attached_jsonc_comment_of_121_characters_fails(self) -> None:
        rel = f"skills/{DEMO}/SKILL.md"
        text = (self.root / rel).read_text()

        def with_comment(length: int) -> str:
            code = '{"snapshots": false, "url": "https://example.com"}//' + "a" * (length - 2)
            return text + "\n```jsonc\n" + code + "\n```\n"

        self.write(rel, with_comment(120))
        self.assert_passes()
        self.write(rel, with_comment(121))
        self.assert_fails_with("code comment of 121 characters")

    def test_sentence_copied_into_the_readme_fails(self) -> None:
        self.edit(
            f"skills/{DEMO}/README.md",
            "It covers Demo settings.",
            "Demo keeps every user setting in **one TOML file** under the home\ndirectory of the user.",
        )
        self.assert_fails_with(f"skills/{DEMO}/README.md repeats SKILL.md or a reference")

    # -- requirements and exceptions ----------------------------------------

    def test_undeclared_missing_topic_fails(self) -> None:
        del self.standard["skills"][DEMO]["topics"]["hooks"]
        self.save_standard()
        self.assert_fails_with(f"{DEMO} is missing topic:hooks")

    def test_deleting_a_covered_reference_fails(self) -> None:
        (self.root / f"skills/{DEMO}/references/hooks.md").unlink()
        self.assert_fails_with(f"{DEMO} is missing topic:hooks")

    def map_skills_to_a_section(self, content: str) -> None:
        self.standard["skills"][DEMO]["topics"]["skills"] = "references/skills.md#Skills and plugins"
        self.save_standard()
        self.write(f"skills/{DEMO}/references/skills.md", content)

    def test_deleting_a_mapped_section_fails(self) -> None:
        rel = f"skills/{DEMO}/references/skills.md"
        for level in ("##", "###"):
            with self.subTest(level=level):
                self.map_skills_to_a_section(f"# skills\n\n## Keys\n\n{level} Skills and plugins\n")
                self.assert_passes()
                self.edit(rel, f"{level} Skills and plugins\n", "")
                self.assert_fails_with(f"{DEMO} is missing topic:skills")

    def test_heading_only_inside_a_code_fence_does_not_count(self) -> None:
        self.map_skills_to_a_section("# skills\n\n## Keys\n\n```markdown\n## Skills and plugins\n```\n")
        self.assert_fails_with(f"{DEMO} is missing topic:skills")

    def test_a_deeply_indented_backtick_line_does_not_close_the_fence(self) -> None:
        # Indented four spaces, the second ``` is content of the block, so the heading after
        # it is still inside the example and does not count.
        self.map_skills_to_a_section(
            "# skills\n\n## Keys\n\n```markdown\n    ```\n## Skills and plugins\n```\n"
        )
        self.assert_fails_with(f"{DEMO} is missing topic:skills")

    def test_a_list_nested_fence_still_closes(self) -> None:
        self.map_skills_to_a_section(
            "# skills\n\n1. Step:\n\n    ```bash\n    echo hi\n    ```\n\n## Skills and plugins\n"
        )
        self.assert_passes()

    def test_a_fence_opened_on_a_list_marker_line_closes(self) -> None:
        self.map_skills_to_a_section(
            "# skills\n\n- ```bash\n  echo hi\n  ```\n\n## Skills and plugins\n"
        )
        self.assert_passes()

    def test_backticks_in_indented_code_open_no_fence(self) -> None:
        # Outside a list, four spaces make indented code, so the heading after it counts.
        self.map_skills_to_a_section(
            "# skills\n\nSome text.\n\n    ```\n\n## Skills and plugins\n"
        )
        self.assert_passes()

    def test_a_heading_indented_up_to_three_spaces_counts(self) -> None:
        self.map_skills_to_a_section("# skills\n\n   ## Skills and plugins\n")
        self.assert_passes()
        self.map_skills_to_a_section("# skills\n\n    ## Skills and plugins\n")
        self.assert_fails_with(f"{DEMO} is missing topic:skills")

    def test_a_heading_with_closing_hashes_counts(self) -> None:
        self.map_skills_to_a_section("# skills\n\n## Skills and plugins ##\n")
        self.assert_passes()

    def test_a_mapping_without_a_heading_needs_only_the_file(self) -> None:
        self.write(f"skills/{DEMO}/references/skills.md", "")
        self.assert_passes()

    def test_an_exception_does_not_hide_a_broken_mapping(self) -> None:
        (self.root / f"skills/{DEMO}/references/hooks.md").unlink()
        self.except_for(DEMO, "topic:hooks", known_gap=7)
        self.assert_fails_with(f"{DEMO} is missing topic:hooks")

    def test_known_gap_passes_and_is_reported(self) -> None:
        del self.standard["skills"][DEMO]["scripts"]["validator"]
        self.except_for(DEMO, "script:validator", known_gap=7)
        self.assertEqual(self.assert_passes(), [f"KNOWN GAP {DEMO} script:validator (#7)"])

    def test_not_applicable_passes_silently(self) -> None:
        del self.standard["skills"][DEMO]["topics"]["hooks"]
        self.except_for(DEMO, "topic:hooks", not_applicable="Demo has no hooks.")
        self.assertEqual(self.assert_passes(), [])

    def test_exception_on_a_met_requirement_is_stale(self) -> None:
        self.except_for(DEMO, "topic:hooks", known_gap=7)
        self.assert_fails_with(f"{DEMO} has a stale exception for topic:hooks")

    def test_exception_for_one_skill_does_not_cover_another(self) -> None:
        for name in (DEMO, OTHER):
            del self.standard["skills"][name]["topics"]["hooks"]
        self.except_for(DEMO, "topic:hooks", known_gap=7)
        failures, _ = self.validate()
        self.assertEqual(failures, [f"{OTHER} is missing topic:hooks"])

    def test_malformed_exceptions_fail(self) -> None:
        cases = {
            "unknown skill or requirement": {"requirement": "topic:*", "known_gap": 7},
            "needs skill, requirement": {"requirement": "topic:hooks", "not_applicable": " "},
        }
        for message, entry in cases.items():
            self.standard["exceptions"] = [{"skill": DEMO, **entry}]
            self.save_standard()
            with self.subTest(message=message):
                self.assert_fails_with(message)

    def test_missing_file_and_license_fail(self) -> None:
        (self.root / f"skills/{DEMO}/CHANGELOG.md").unlink()
        self.edit(f"skills/{DEMO}/SKILL.md", "license: MIT\n", "license: Apache-2.0\n")
        self.assert_fails_with("is missing file:CHANGELOG.md", "is missing frontmatter:license")

    def test_family_skill_left_out_of_the_standard_fails(self) -> None:
        self.write("skills/client-config-new/SKILL.md", DEMO_SKILL_MD.format(name="client-config-new"))
        self.assert_fails_with("client-config skill list drift")

    def test_required_files_of_an_enforced_family_are_checked(self) -> None:
        family = self.standard["families"]["client-config"]
        family["required_files"] = ["prompt-guide"]
        self.save_standard()
        self.assert_fails_with(f"{DEMO} is missing file:prompt-guide")

    def test_unenforced_family_is_reported_not_checked(self) -> None:
        self.standard["families"]["client-config"].update(enforced=False, tracking_issue=188)
        self.except_for(DEMO, "file:sources.json", known_gap=183)
        (self.root / f"skills/{DEMO}/sources.json").unlink()
        (self.root / f"skills/{OTHER}/README.md").unlink()
        self.assertEqual(
            self.assert_passes(),
            ["NOT ENFORCED client-config family (#188)", f"KNOWN GAP {DEMO} file:sources.json (#183)"],
        )
        self.write(f"skills/{DEMO}/sources.json", "{}\n")
        self.assertIn(f"CLOSED GAP, delete its exception: {DEMO} file:sources.json (#183)", self.assert_passes())


class RepositoryStandardTest(unittest.TestCase):
    def test_a_pass_with_gaps_prints_them(self) -> None:
        result = subprocess.run(
            [sys.executable, str(REPO / "scripts" / SCRIPT_NAME)], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        # Expect exactly the gaps the standard declares, so closing one changes nothing here.
        standard = yaml.safe_load(
            (REPO / ".agents/skills/skill-family-standards/standard.yaml").read_text()
        )
        printed = re.findall(r"^(?:KNOWN GAP|CLOSED GAP, delete its exception:) (.+)$", result.stdout, re.M)
        expected = [
            f"{gap['skill']} {gap['requirement']} (#{gap['known_gap']})"
            for gap in standard.get("exceptions", [])
            if "known_gap" in gap
        ]
        self.assertEqual(sorted(printed), sorted(expected))


if __name__ == "__main__":
    unittest.main()
