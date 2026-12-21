#!/usr/bin/env python3
"""Validate documentation coverage for repository agents, harnesses, and skills, the source
manifests of the skills that refresh themselves from upstream documentation, and the skill
family standards in .agents/skills/skill-family-standards/standard.yaml.

Run with ``--write`` after changing an agent roster or client format to refresh
the generated inventory, roster, and install blocks in the topology pages and the
domain specialist roster in ``docs/agents/index.md``. CI runs in check mode (the
default) and fails when generated content or catalog coverage is stale.

``--write`` is all or nothing: it validates every source and every destination first,
and rewrites documentation only when the whole run is clean.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML not found. Activate the repo venv: source .venv/bin/activate")


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
GITHUB_ROOT = "https://github.com/CowboyLogic/ai-dev"


@dataclass(frozen=True)
class Topology:
    name: str
    canonical: str
    formats: dict[str, str]
    harness: str
    documentation: str


TOPOLOGIES = {
    "lane-topology": Topology(
        name="lane-topology",
        canonical="opencode",
        formats={"opencode": "*.md", "copilot": "*.agent.md"},
        harness="opencode-lane",
        documentation="docs/agents/lane-topology.md",
    ),
    "matrix-topology": Topology(
        name="matrix-topology",
        canonical="opencode",
        formats={
            "opencode": "*.md",
            "claude": "*.agent.md",
            "copilot": "*.agent.md",
        },
        harness="opencode",
        documentation="docs/agents/matrix-topology.md",
    ),
}

CLIENT_NAMES = {
    "opencode": "OpenCode",
    "claude": "Claude Code",
    "copilot": "GitHub Copilot",
}

failures: list[str] = []
# Printed on every run without failing it, so a pass with gaps never looks complete.
notes: list[str] = []
checks_run = 0
# Regenerated documentation, held back until every validation has passed.
# Each entry is (text as validated, regenerated text).
pending_writes: dict[Path, tuple[str, str]] = {}


def check(ok: bool, label: str, detail: str = "") -> None:
    global checks_run
    checks_run += 1
    if not ok:
        failures.append(f"{label}{': ' + detail if detail else ''}")


def frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8-sig")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise ValueError(f"no YAML frontmatter in {path.relative_to(ROOT)}")
    data = yaml.safe_load(match.group(1))
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError(
            f"frontmatter in {path.relative_to(ROOT)} must be a mapping, "
            f"not {type(data).__name__}"
        )
    return data, text[match.end() :]


def agent_id(path: Path) -> str:
    return path.name.removesuffix(".agent.md").removesuffix(".md")


def markdown_cell(value: object) -> str:
    return " ".join(str(value).split()).replace("|", r"\|")


def has_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def strip_jsonc(text: str) -> str:
    """Remove comments and trailing commas from JSONC, leaving string contents alone."""

    def string_end(source: str, start: int) -> int:
        i = start + 1
        while i < len(source) and source[i] != '"':
            i += 2 if source[i] == "\\" else 1
        return min(i + 1, len(source))

    without_comments: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == '"':
            end = string_end(text, i)
            without_comments.append(text[i:end])
            i = end
        elif text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                i += 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                raise ValueError("unterminated block comment")
            # A comment separates tokens: tru/**/e must not become true.
            without_comments.append(" ")
            i = end + 2
        else:
            without_comments.append(text[i])
            i += 1
    stripped = "".join(without_comments)

    result: list[str] = []
    i = 0
    while i < len(stripped):
        if stripped[i] == '"':
            end = string_end(stripped, i)
            result.append(stripped[i:end])
            i = end
        elif stripped[i] == ",":
            k = i + 1
            while k < len(stripped) and stripped[k].isspace():
                k += 1
            if not (k < len(stripped) and stripped[k] in "}]"):
                result.append(",")
            i += 1
        else:
            result.append(stripped[i])
            i += 1
    return "".join(result)


def reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not valid JSON")


def load_jsonc(path: Path) -> dict:
    relative = path.relative_to(ROOT)
    try:
        # json.loads accepts NaN and Infinity by default; JSON does not.
        data = json.loads(
            strip_jsonc(path.read_text(encoding="utf-8-sig")),
            parse_constant=reject_constant,
        )
    except ValueError as error:
        raise ValueError(f"{relative}: invalid JSONC ({error})") from error
    if not isinstance(data, dict):
        raise ValueError(f"{relative}: top level must be an object")
    return data


def role_summary(description: object) -> str:
    """Short role label: the first sentence of an agent description."""
    text = " ".join(str(description).split())
    match = re.match(r"(.+?[.!?])(?=\s|$)", text)
    return (match.group(1) if match else text).rstrip(".")


def display_name(identifier: str, metadata: dict, topology: Topology) -> str:
    # OpenCode V2 frontmatter has no `name`; fall back to a mirror that carries one.
    if metadata.get("name"):
        return str(metadata["name"])
    for format_name, pattern in topology.formats.items():
        mirror = ROOT / "agents" / topology.name / format_name / pattern.replace("*", identifier)
        if format_name != topology.canonical and mirror.is_file():
            name = frontmatter(mirror)[0].get("name")
            if name:
                return str(name)
    return identifier.replace("-", " ").title()


def topology_agents(topology: Topology) -> dict[str, tuple[Path, dict, str]]:
    folder = ROOT / "agents" / topology.name / topology.canonical
    pattern = topology.formats[topology.canonical]
    agents: dict[str, tuple[Path, dict, str]] = {}
    for path in sorted(folder.glob(pattern)):
        metadata, body = frontmatter(path)
        agents[agent_id(path)] = (path, metadata, body)
    return agents


def render_inventory(topology: Topology) -> str:
    lines = [
        "<!-- artifact-sync:inventory:start -->",
        "| Kind | Name | Status | Source |",
        "|---|---|---|---|",
    ]
    ordered_formats = [topology.canonical] + sorted(
        name for name in topology.formats if name != topology.canonical
    )
    for format_name in ordered_formats:
        status = "Canonical" if format_name == topology.canonical else "Derived mirror"
        source = f"agents/{topology.name}/{format_name}"
        lines.append(
            f"| Client | {CLIENT_NAMES[format_name]} | {status} | "
            f"[{format_name}/]({GITHUB_ROOT}/tree/main/{source}) |"
        )
    harness_source = f"harness/{topology.harness}"
    lines.append(
        f"| Harness | OpenCode | Runtime configuration | "
        f"[{topology.harness}/]({GITHUB_ROOT}/tree/main/{harness_source}) |"
    )
    lines.append("<!-- artifact-sync:inventory:end -->")
    return "\n".join(lines)


def render_roster(
    topology: Topology, agents: dict[str, tuple[Path, dict, str]]
) -> str:
    lines = [
        "<!-- artifact-sync:roster:start -->",
        "| Agent | Model | Role | Source |",
        "|---|---|---|---|",
    ]
    for identifier, (path, metadata, _) in ordered_agents(agents):
        name = markdown_cell(display_name(identifier, metadata, topology))
        model = markdown_cell(metadata.get("model", "Not pinned"))
        role = markdown_cell(role_summary(metadata.get("description", "")))
        relative_path = path.relative_to(ROOT).as_posix()
        lines.append(
            f"| **{name}** | `{model}` | {role} | "
            f"[{path.name}]({GITHUB_ROOT}/blob/main/{relative_path}) |"
        )
    lines.append("<!-- artifact-sync:roster:end -->")
    return "\n".join(lines)


def ordered_agents(
    agents: dict[str, tuple[Path, dict, str]]
) -> list[tuple[str, tuple[Path, dict, str]]]:
    return sorted(
        agents.items(),
        key=lambda item: (item[1][1].get("mode") != "primary", item[0]),
    )


def render_install(
    topology: Topology, agents: dict[str, tuple[Path, dict, str]]
) -> str:
    pattern = topology.formats["copilot"]
    lines = [
        "<!-- artifact-sync:install:start -->",
        "```bash",
        f"# Install all {len(agents)} agents",
    ]
    if topology.name == "lane-topology":
        lines.extend([
            'lane_copilot_agents_dir="${COPILOT_HOME:-$HOME/.copilot}/agents"',
            'mkdir -p "$lane_copilot_agents_dir"',
        ])
    for identifier, _ in ordered_agents(agents):
        file_name = pattern.replace("*", identifier)
        if topology.name == "lane-topology":
            lines.append(
                f'cp "$HOME/src/ai-dev/agents/{topology.name}/copilot/{file_name}" '
                '"$lane_copilot_agents_dir/"'
            )
        else:
            lines.append(
                f"gh copilot agent install CowboyLogic/ai-dev/agents/"
                f"{topology.name}/copilot/{file_name}"
            )
    lines.extend(["```", "<!-- artifact-sync:install:end -->"])
    return "\n".join(lines)


def specialist_agents() -> dict[str, tuple[Path, dict, str]]:
    agents: dict[str, tuple[Path, dict, str]] = {}
    for path in sorted((ROOT / "agents").glob("*.agent.md")):
        metadata, body = frontmatter(path)
        agents[agent_id(path)] = (path, metadata, body)
    return agents


def render_specialists(agents: dict[str, tuple[Path, dict, str]]) -> str:
    lines = [
        "<!-- artifact-sync:specialists:start -->",
        "| Agent | Role |",
        "|---|---|",
    ]
    # Single-skill agents first, then the coordinators that delegate to them.
    ordered = sorted(agents.items(), key=lambda item: ("agents" in item[1][1], item[0]))
    for identifier, (path, metadata, _) in ordered:
        role = markdown_cell(role_summary(metadata.get("description", "")))
        relative_path = path.relative_to(ROOT).as_posix()
        lines.append(f"| [**{identifier}**]({GITHUB_ROOT}/blob/main/{relative_path}) | {role} |")
    lines.append("<!-- artifact-sync:specialists:end -->")
    return "\n".join(lines)


def block_span(text: str, block_name: str) -> tuple[int, int]:
    """Span of the one generated block, markers included; raise unless the markers are sound."""
    start_marker = f"<!-- artifact-sync:{block_name}:start -->"
    end_marker = f"<!-- artifact-sync:{block_name}:end -->"
    starts = [m.start() for m in re.finditer(re.escape(start_marker), text)]
    ends = [m.start() for m in re.finditer(re.escape(end_marker), text)]
    if len(starts) != 1 or len(ends) != 1:
        raise ValueError(
            f"artifact-sync:{block_name} needs exactly one start and one end marker, "
            f"found {len(starts)} start and {len(ends)} end"
        )
    if starts[0] > ends[0]:
        raise ValueError(f"artifact-sync:{block_name} end marker precedes its start marker")
    return starts[0], ends[0] + len(end_marker)


def generated_block(text: str, block_name: str) -> str:
    start, end = block_span(text, block_name)
    return text[start:end]


def replace_generated_block(text: str, block_name: str, replacement: str) -> str:
    start, end = block_span(text, block_name)
    return text[:start] + replacement + text[end:]


def sync_blocks(doc_path: Path, expected: dict[str, str], write: bool) -> None:
    """Check each generated block in a page, or stage its regeneration for --write.

    Malformed markers fail in both modes. Stale content fails only in check mode,
    because refreshing it is what --write is for. Nothing is written here: the staged
    page is written by main() once the whole run has validated.
    """
    label = doc_path.relative_to(ROOT).as_posix()
    original = text = doc_path.read_text(encoding="utf-8")
    try:
        spans = sorted((*block_span(text, name), name) for name in expected)
    except ValueError as error:
        check(False, f"{label}: {error}")
        return
    for (_, previous_end, previous), (start, _, name) in zip(spans, spans[1:]):
        if start < previous_end:
            check(False, f"{label}: artifact-sync:{name} block overlaps artifact-sync:{previous}")
            return
    for block_name, replacement in expected.items():
        try:
            if write:
                text = replace_generated_block(text, block_name, replacement)
                check(True, label)
            else:
                check(
                    generated_block(text, block_name) == replacement,
                    f"{label}: stale generated {block_name}",
                    f"run {SCRIPT.relative_to(ROOT)} --write",
                )
        except ValueError as error:
            check(False, f"{label}: {error}")
            return
    if write:
        pending_writes[doc_path] = (original, text)


def flush_writes(pending: dict[Path, tuple[str, str]]) -> list[str]:
    """Write staged pages, unless one changed on disk since it was validated.

    Every page is re-read first, so a page edited mid-run aborts the whole write
    rather than being overwritten. If a write itself fails, the pages already
    written are restored, so no page is left half refreshed.
    """
    errors: list[str] = []
    for path, (validated, _) in pending.items():
        try:
            if path.read_text(encoding="utf-8") != validated:
                errors.append(f"{path} changed while the validator was running; rerun it")
        except OSError as error:
            errors.append(f"cannot re-read {path}: {error}")
    if errors:
        return errors
    written: list[Path] = []
    try:
        for path, (validated, regenerated) in pending.items():
            if regenerated != validated:
                # Track first: a write that fails midway can still truncate the page.
                written.append(path)
                path.write_text(regenerated, encoding="utf-8")
    except OSError as error:
        errors.append(f"write failed, restoring the pages already written: {error}")
        for path in written:
            try:
                path.write_text(pending[path][0], encoding="utf-8")
            except OSError as restore_error:
                errors.append(f"could not restore {path}: {restore_error}")
    return errors


def validate_topology(topology: Topology, write: bool) -> None:
    topology_root = ROOT / "agents" / topology.name
    agents = topology_agents(topology)
    check(bool(agents), f"{topology.name}: canonical roster is empty")
    for identifier, (path, metadata, _) in agents.items():
        check(
            has_text(metadata.get("description")),
            f"{topology.name}: {identifier} needs a non-empty string description",
            path.relative_to(ROOT).as_posix(),
        )

    canonical_ids = set(agents)
    for format_name, pattern in topology.formats.items():
        folder = topology_root / format_name
        files = {agent_id(path): path for path in folder.glob(pattern)}
        check(
            set(files) == canonical_ids,
            f"{topology.name}: {format_name} roster drift",
            f"expected {sorted(canonical_ids)}, found {sorted(files)}",
        )
        if format_name == topology.canonical:
            continue
        for identifier in sorted(canonical_ids & set(files)):
            metadata, body = frontmatter(files[identifier])
            canonical_metadata = agents[identifier][1]
            check(
                body == agents[identifier][2],
                f"{topology.name}: {identifier} body differs in {format_name}",
            )
            check(
                metadata.get("description") == canonical_metadata.get("description"),
                f"{topology.name}: {identifier} description differs in {format_name}",
            )

    harness = ROOT / "harness" / topology.harness
    check(harness.is_dir(), f"{topology.name}: missing harness", str(harness))
    harness_config = harness / "opencode.jsonc"
    check(harness_config.is_file(), f"{topology.name}: missing opencode.jsonc")
    if harness_config.is_file():
        default_agent = load_jsonc(harness_config).get("default_agent")
        check(
            has_text(default_agent),
            f"{topology.name}: harness has no top-level default_agent string",
        )
        if has_text(default_agent):
            check(
                default_agent in canonical_ids,
                f"{topology.name}: harness default_agent is not in the roster",
                default_agent,
            )

    sync_blocks(
        ROOT / topology.documentation,
        {
            "inventory": render_inventory(topology),
            "roster": render_roster(topology, agents),
            "install": render_install(topology, agents),
        },
        write,
    )


def validate_specialists(write: bool) -> None:
    agents = specialist_agents()
    check(bool(agents), "domain specialist roster is empty")
    for identifier, (path, metadata, _) in agents.items():
        check(
            has_text(metadata.get("description")),
            f"domain specialist {identifier} needs a non-empty string description",
            str(path.relative_to(ROOT)),
        )
    sync_blocks(
        ROOT / "docs/agents/index.md", {"specialists": render_specialists(agents)}, write
    )


class _MkdocsLoader(yaml.SafeLoader):
    """Safe loader that tolerates mkdocs.yml's custom tags (!!python/name and friends)."""


_MkdocsLoader.add_multi_constructor("", lambda loader, suffix, node: None)


def nav_files(node: object) -> set[str]:
    """Every page path named anywhere in a MkDocs nav tree."""
    if isinstance(node, str):
        return {node}
    if isinstance(node, list):
        return set().union(*(nav_files(item) for item in node)) if node else set()
    if isinstance(node, dict):
        return set().union(*(nav_files(item) for item in node.values())) if node else set()
    return set()


def validate_skills() -> None:
    skill_files = sorted((ROOT / "skills").glob("*/SKILL.md"))
    skill_ids = {path.parent.name for path in skill_files}
    check(bool(skill_ids), "skill inventory is empty")
    for path in skill_files:
        try:
            metadata, _ = frontmatter(path)
        except ValueError as error:
            check(False, f"skill frontmatter is invalid: {error}")
            continue
        check(
            metadata.get("name") == path.parent.name,
            "skill frontmatter name does not match directory",
            str(path.relative_to(ROOT)),
        )

    docs_text = (ROOT / "docs/skills/index.md").read_text()
    documented = set(
        re.findall(
            rf"{re.escape(GITHUB_ROOT)}/tree/main/skills/([a-z0-9-]+)", docs_text
        )
    )
    check(
        documented == skill_ids,
        "docs/skills/index.md skill coverage drift",
        f"expected {sorted(skill_ids)}, found {sorted(documented)}",
    )

    mkdocs = yaml.load((ROOT / "mkdocs.yml").read_text(), Loader=_MkdocsLoader)
    nav = nav_files(mkdocs.get("nav", []) if isinstance(mkdocs, dict) else [])
    for identifier in sorted(skill_ids):
        page = f"skills/{identifier}.md"
        check(
            (ROOT / "docs" / page).is_file(),
            f"skill {identifier} has no overview page",
            f"docs/{page}",
        )
        check(
            page in nav,
            f"skill {identifier} overview page is not in the mkdocs.yml nav",
            page,
        )

    readme_text = (ROOT / "skills/README.md").read_text()
    readme_links = set(
        re.findall(r"\]\(([a-z0-9-]+)/(?:README|SKILL)\.md\)", readme_text)
    )
    check(
        readme_links == skill_ids,
        "skills/README.md skill coverage drift",
        f"expected {sorted(skill_ids)}, found {sorted(readme_links)}",
    )

    catalog = yaml.safe_load((ROOT / "cerebro-catalog.yaml").read_text())
    if catalog is None:
        catalog = {}
    if not isinstance(catalog, dict):
        check(False, "cerebro-catalog.yaml must be a mapping")
        return
    artifacts = catalog.get("artifacts", [])
    if not isinstance(artifacts, list):
        check(False, "cerebro-catalog.yaml artifacts must be a list")
        return
    skill_artifacts = []
    for position, artifact in enumerate(artifacts):
        if not isinstance(artifact, dict):
            check(False, f"cerebro-catalog.yaml artifact {position} must be a mapping")
        elif artifact.get("type") == "skill":
            if has_text(artifact.get("id")):
                skill_artifacts.append(artifact)
            else:
                check(
                    False,
                    f"cerebro-catalog.yaml skill artifact {position} needs a non-empty string id",
                    repr(artifact.get("id")),
                )
    catalog_ids = [artifact["id"] for artifact in skill_artifacts]
    check(
        len(catalog_ids) == len(set(catalog_ids)),
        "cerebro-catalog.yaml contains duplicate skill ids",
    )
    check(
        set(catalog_ids) == skill_ids,
        "cerebro-catalog.yaml skill coverage drift",
        f"expected {sorted(skill_ids)}, found {sorted(catalog_ids)}",
    )
    for artifact in skill_artifacts:
        identifier = artifact["id"]
        check(
            artifact.get("source") == f"skills/{identifier}",
            f"cerebro-catalog.yaml has stale source for {identifier}",
            str(artifact.get("source")),
        )


MANIFEST_KEYS = {"schema_version", "index", "release_notes", "references", "authored"}
RELEASE_LINE_KEYS = {
    "github-releases": {"type", "repo", "tag_prefix", "inventory"},
    "changelog": {"type", "url", "heading_regex", "inventory"},
    "changelog-html": {"type", "url", "heading_regex", "inventory"},
}
INVENTORY_KEYS = {
    "npm": {"type", "package"},
    "github-tags": {"type", "repo", "tag_prefix"},
    "json-list": {"type", "url", "list", "field", "tag_prefix"},
}
CANONICAL_UPDATER = "scripts/update_references.py"
SKILL_UPDATER = "scripts/update-references.py"
SELF_UPDATE_START = "<!-- self-update:start -->"
SELF_UPDATE_END = "<!-- self-update:end -->"


def is_web_url(value: object) -> bool:
    return isinstance(value, str) and value.startswith(("https://", "http://"))


def is_record(value: object, hashes: tuple[str, ...] = ("sha256",)) -> bool:
    """One fetched or reconciled record in a manifest's state."""
    return (
        isinstance(value, dict)
        and set(value) == {*hashes, "on"}
        and all(
            isinstance(value[key], str) and re.fullmatch(r"[0-9a-f]{64}", value[key]) is not None
            for key in hashes
        )
        and isinstance(value["on"], str)
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value["on"]) is not None
    )


def is_state_entry(value: object) -> bool:
    """A URL's state: what was fetched, and what each of its mappings has accepted."""
    if not isinstance(value, dict) or not value or not set(value) <= {"fetched", "reconciled"}:
        return False
    reconciled = value.get("reconciled", {})
    return (
        ("fetched" not in value or is_record(value["fetched"]))
        and isinstance(reconciled, dict)
        and all(
            is_record(record, ("sha256",) if key == "index" else ("sha256", "covers_sha256"))
            for key, record in reconciled.items()
        )
    )


def check_inventory(where: str, inventory: object) -> None:
    """The list of published releases a release line is checked against."""
    kind = inventory.get("type") if isinstance(inventory, dict) else None
    if not isinstance(kind, str) or kind not in INVENTORY_KEYS:
        check(False, f"{where}.inventory needs a type of {', '.join(INVENTORY_KEYS)}")
        return
    check(
        set(inventory) == INVENTORY_KEYS[kind] and all(has_text(v) for v in inventory.values()),
        f"{where}.inventory needs exactly {', '.join(sorted(INVENTORY_KEYS[kind]))}",
    )
    if kind == "json-list":
        check(
            str(inventory.get("url", "")).startswith("https://"),
            f"{where}.inventory.url must be an https URL",
        )


def check_release_line(label: str, name: str, line: object) -> None:
    where = f"{label} release_notes.{name}"
    kind = line.get("type") if isinstance(line, dict) else None
    if not isinstance(kind, str) or kind not in RELEASE_LINE_KEYS:
        check(False, f"{where} needs a type of {', '.join(RELEASE_LINE_KEYS)}")
        return
    check(
        re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]*", name) is not None,
        f"{where} is not usable as a folder name",
    )
    check(
        set(line) == RELEASE_LINE_KEYS[kind]
        and all(has_text(line[key]) for key in line if key != "inventory"),
        f"{where} needs exactly {', '.join(sorted(RELEASE_LINE_KEYS[kind]))}",
    )
    if "inventory" in RELEASE_LINE_KEYS[kind]:
        check_inventory(where, line.get("inventory"))
    if "url" in line:
        check(is_web_url(line["url"]), f"{where}.url must be an http(s) URL")
    if has_text(line.get("heading_regex")):
        try:
            groups = re.compile(line["heading_regex"]).groupindex
        except re.error as error:
            check(False, f"{where}.heading_regex does not compile", str(error))
        else:
            check("version" in groups, f"{where}.heading_regex needs a 'version' group")


def validate_manifest(skill: Path) -> None:
    """The schema of one skill's sources.json and its coverage of references/."""
    label = f"skills/{skill.name}/sources.json"
    try:
        data = json.loads((skill / "sources.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        check(False, f"{label} cannot be read", str(error))
        return
    if not isinstance(data, dict):
        check(False, f"{label} top level must be an object")
        return
    check(
        MANIFEST_KEYS <= set(data) <= MANIFEST_KEYS | {"state"},
        f"{label} keys do not match schema version 1",
        f"expected {sorted(MANIFEST_KEYS)} and optionally state, found {sorted(data)}",
    )
    version = data.get("schema_version")
    check(type(version) is int and version == 1, f"{label} schema_version must be 1")
    check(is_web_url(data.get("index")), f"{label} index must be an http(s) URL")
    sections = {}
    for key in ("release_notes", "references", "authored", "state"):
        value = data.get(key, {})
        check(isinstance(value, dict), f"{label} {key} must be an object")
        sections[key] = value if isinstance(value, dict) else {}

    for name, line in sections["release_notes"].items():
        check_release_line(label, name, line)

    # Every URL the manifest uses, with its current mappings.
    used = {data["index"]: {"index"}} if is_web_url(data.get("index")) else {}
    for name, entry in sections["references"].items():
        urls = entry.get("urls") if isinstance(entry, dict) else None
        if isinstance(urls, list):
            for url in urls:
                if isinstance(url, str):
                    used.setdefault(url, set()).add(name)
        check(
            isinstance(entry, dict)
            and set(entry) == {"covers", "urls"}
            and has_text(entry["covers"])
            and isinstance(urls, list)
            and bool(urls)
            and all(is_web_url(url) for url in urls),
            f"{label} references[{name}] needs a covers text and a list of http(s) urls",
        )
    for name, reason in sections["authored"].items():
        check(has_text(reason), f"{label} authored[{name}] needs a reason")

    present = {
        path.relative_to(skill).as_posix()
        for path in (skill / "references").rglob("*")
        if path.is_file()
    }
    mapped, authored = set(sections["references"]), set(sections["authored"])
    check(
        not mapped & authored,
        f"{label} lists files as both mapped and authored",
        ", ".join(sorted(mapped & authored)),
    )
    check(
        not present - mapped - authored,
        f"{label} has unmapped reference files",
        ", ".join(sorted(present - mapped - authored)),
    )
    check(
        not (mapped | authored) - present,
        f"{label} lists reference files that do not exist",
        ", ".join(sorted((mapped | authored) - present)),
    )

    for url, entry in sections["state"].items():
        check(url in used, f"{label} has state for a URL it does not use; delete it", url)
        check(is_state_entry(entry), f"{label} state for {url} is not a fetched or reconciled record")
        reconciled = entry.get("reconciled") if isinstance(entry, dict) else None
        if url in used and isinstance(reconciled, dict):
            check(
                set(reconciled) <= used[url],
                f"{label} has a reconciled entry that is not a current mapping; delete it",
                f"{url}: {', '.join(sorted(set(reconciled) - used[url]))}",
            )


def self_update_block(skill: Path) -> str | None:
    """The shared block of a SKILL.md, or None after reporting why there is none."""
    label = f"skills/{skill.name}/SKILL.md"
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    start, end = text.find(SELF_UPDATE_START), text.find(SELF_UPDATE_END)
    if text.count(SELF_UPDATE_START) != 1 or text.count(SELF_UPDATE_END) != 1 or start > end:
        check(False, f"{label} needs one self-update start marker followed by one end marker")
        return None
    check(
        re.search(r"^#+ Client-specific checks$", text[end:], re.MULTILINE) is not None,
        f"{label} has no 'Client-specific checks' section after the self-update block",
    )
    return text[start:end]


def validate_manifests() -> None:
    skills = sorted(path.parent for path in (ROOT / "skills").glob("*/SKILL.md"))
    canonical_path = ROOT / CANONICAL_UPDATER
    canonical = canonical_path.read_bytes() if canonical_path.is_file() else None
    check(canonical is not None, f"{CANONICAL_UPDATER} is missing")
    blocks: dict[str, str] = {}
    for skill in skills:
        # A client-config skill must have a manifest; any skill with one gets the same checks.
        required = skill.name.startswith("client-config-")
        has_manifest = (skill / "sources.json").is_file()
        if not (required or has_manifest):
            continue
        check(
            not (skill / "assets" / "sources.json").exists(),
            f"skills/{skill.name}/assets/sources.json is left over; sources.json lives at the skill root",
        )
        check(has_manifest, f"skill {skill.name} has no sources.json")
        if has_manifest:
            validate_manifest(skill)
            copy = skill / SKILL_UPDATER
            check(
                copy.is_file() and copy.read_bytes() == canonical,
                f"skills/{skill.name}/{SKILL_UPDATER} differs from {CANONICAL_UPDATER}",
                "copy the canonical script over it",
            )
        block = self_update_block(skill)
        if block is not None:
            blocks[skill.name] = block
    if blocks:
        shared = max(blocks.values(), key=list(blocks.values()).count)
        for name, block in blocks.items():
            check(
                block == shared,
                f"skills/{name}/SKILL.md self-update block differs from the other skills with a manifest",
            )


STANDARD = ".agents/skills/skill-family-standards/standard.yaml"
MAX_COMMENT = 120
MIN_SHARED_SENTENCE = 60
HISTORY = re.compile(r"\b(?:verified|tested|checked against)\b", re.IGNORECASE)
BASIS = re.compile(
    r"(?:> )?Basis: (?P<tool>.+?) (?P<version>\d+(?:\.\d+)+), "
    r"last verified (?P<date>\d{4}-\d{2}-\d{2})\."
)
BANNER_ITEM = re.compile(
    r"verified against \[(?P<label>[^\]]+)\]\(https://[^)\s]+\) "
    r"\(released \d{4}-\d{2}-\d{2}; last verified (?P<date>\d{4}-\d{2}-\d{2})\)"
)
BANNER_FORMAT = (
    "expected '**<Tool> version:** verified against [<Tool> <version>](<https url>) "
    "(released <date>; last verified <date>)'"
)
SLASH_COMMENTS = {"json", "jsonc", "json5", "js", "javascript", "ts", "typescript", "jsx", "tsx"}
HASH_COMMENTS = {
    "bash", "sh", "shell", "zsh", "toml", "yaml", "yml", "python", "py", "ruby",
    "starlark", "rules", "ini", "dockerfile", "powershell", "ps1", "pwsh",
}


LITERAL_SINGLE_QUOTES = {"toml", "bash", "sh", "shell", "zsh"}
ATTACHED_HASH_COMMENTS = {"toml", "python", "py", "starlark", "rules"}


def markdown_lines(text: str):
    """Each line with its fence language, which is None outside fenced code.

    The fence delimiters themselves are left out.
    """
    fence = language = None
    opened_at = 0
    list_column: int | None = None  # where the current list item's content starts
    for line in text.splitlines():
        unquoted = re.sub(r"^\s{0,3}(?:>\s?)+", "", line)
        indent = len(unquoted) - len(unquoted.lstrip(" "))
        if fence is None and unquoted.strip():
            item = re.match(r"\s*(?:[-*+]|\d{1,9}[.)])\s+", unquoted)
            if item:
                list_column = item.end()
            elif list_column is not None and indent < 2:
                list_column = None
            # A fence can open on the same line as a list marker, as in "- ```bash"; its
            # content then starts where the marker ends.
            if item and re.match(r"`{3,}|~{3,}", unquoted[item.end():]):
                indent = item.end()
        marker = re.match(r"(`{3,}|~{3,})\s*(.*)$", unquoted[indent:])
        # Outside a list item, a line indented four spaces or more is indented code, as in
        # GFM, so backticks there open no fence.
        opener_ok = indent <= 3 or (list_column is not None and indent - list_column <= 3)
        if fence is None and marker and opener_ok and not ("`" in marker[1] and "`" in marker[2]):
            fence, language = marker[1], marker[2].split(" ")[0].lower()
            opened_at = indent
        # A closing fence may sit at most three spaces deeper than its opening fence; a deeper
        # one is content of the block, as in GFM.
        elif fence and marker and marker[1].startswith(fence) and not marker[2] and indent - opened_at <= 3:
            fence = language = None
        else:
            yield line, language


MULTILINE_STRINGS = {"toml", "python", "py", "starlark"}


def closing_delimiter(line: str, start: int, triple: str, language: str) -> int:
    """Where a triple-quoted string closes on this line, or -1. A backslash escapes a quote
    except in TOML's literal \'\'\' strings."""
    escapes = not (triple == "\'\'\'" and language == "toml")
    i = start
    while i < len(line):
        if escapes and line[i] == "\\":
            i += 2
            continue
        if line.startswith(triple, i):
            return i
        i += 1
    return -1


def outside_multiline_strings(line: str, language: str, open_string: str | None):
    """A TOML or Python code line with every string literal emptied and any comment kept
    whole, and the delimiter of a triple-quoted string still open at its end, or None."""
    if language not in MULTILINE_STRINGS:
        return line, None
    out: list[str] = []
    i = 0
    if open_string:
        end = closing_delimiter(line, 0, open_string, language)
        if end < 0:
            return "", open_string
        out.append('""')
        i = end + 3
    while i < len(line):
        char = line[i]
        if char == "#":
            out.append(line[i:])
            break
        triple = line[i : i + 3]
        if triple in ('"""', "\'\'\'"):
            end = closing_delimiter(line, i + 3, triple, language)
            if end < 0:
                return "".join(out), triple
            out.append('""')
            i = end + 3
            continue
        if char in "\"'":
            # TOML single-quoted strings are literal; the others honor backslash escapes.
            literal = char == "'" and language == "toml"
            j = i + 1
            while j < len(line) and line[j] != char:
                j += 2 if line[j] == "\\" and not literal else 1
            out.append('""')
            i = j + 1
            continue
        out.append(char)
        i += 1
    return "".join(out), None


def code_comment(line: str, language: str) -> str:
    """The comment on one line of code, markers included, or an empty string."""
    if language in ("markdown", "md"):
        return ""
    markers = ("//",) if language in SLASH_COMMENTS else ("#",) if language in HASH_COMMENTS else ("#", "//")
    quote = ""
    i = 0
    while i < len(line):
        if quote:
            # Single-quoted TOML and shell strings are literal: a backslash escapes nothing.
            if line[i] == "\\" and not (quote == "'" and language in LITERAL_SINGLE_QUOTES):
                i += 1
            elif line[i] == quote:
                quote = ""
        elif line[i] in "\"'`" and line[i] in line[i + 1 :]:
            quote = line[i]
        elif line.startswith(markers, i) and (
            i == 0
            or line[i - 1].isspace()
            # Outside a string, `//` in a slash-comment language and `#` in TOML or Python-like
            # code start a comment wherever they are.
            or language in SLASH_COMMENTS
            or language in ATTACHED_HASH_COMMENTS
        ):
            return line[i:].rstrip()
        i += 1
    return ""


def heading(line: str, levels: str = "##") -> str | None:
    """The text of an ATX heading of one of these levels, which GFM allows to be indented up
    to three spaces, or None."""
    match = re.match(rf" {{0,3}}(?:{levels}) +(.*?)\s*$", line)
    if not match:
        return None
    # An optional closing sequence of #s, after a space, is not part of the text.
    return re.sub(r"(?:^|\s+)#+$", "", match[1]).rstrip()


def is_section_start(line: str) -> bool:
    return heading(line) is not None


def section_headings(text: str) -> list[str]:
    return [
        text_
        for line, language in markdown_lines(text)
        if language is None and (text_ := heading(line)) is not None
    ]


def has_section(path: Path, title: str) -> bool:
    """Whether a file has a level-2 or level-3 heading with exactly this text."""
    text = frontmatter_free(path.read_text(encoding="utf-8"))

    def heading_of(line: str) -> str | None:
        return heading(line, "##|###")

    return any(
        language is None and heading_of(line) == title
        for line, language in markdown_lines(text)
    )


def heading_spec(entry: object) -> tuple[str, bool, str | None]:
    """(pattern, optional, path whose presence makes it required) of one outline entry."""
    if isinstance(entry, str):
        return entry, False, None
    return entry["pattern"], entry.get("optional", False), entry.get("required_if")


def requirement_ids(common: dict, family: dict) -> set[str]:
    """Every requirement an exception may name for a skill of this family."""
    return (
        {f"frontmatter:{key}" for key in common["frontmatter"]}
        | {f"file:{name}" for name in common["files"] + family.get("required_files", [])}
        | ({"evals"} if "evals" in family else set())
        | {f"topic:{topic}" for topic in family.get("topics", [])}
        | {f"script:{role}" for role in family.get("script_roles", [])}
        | {f"heading:{heading_spec(entry)[0]}" for entry in family["skill_headings"]}
        | {f"readme-heading:{heading_spec(entry)[0]}" for entry in common["readme_headings"]}
    )


def load_exceptions(standard: dict, owners: dict[str, dict]) -> dict[tuple[str, str], dict]:
    found: dict[tuple[str, str], dict] = {}
    for entry in standard.get("exceptions") or []:
        kind = set(entry) - {"skill", "requirement"}
        value = entry.get("not_applicable", entry.get("known_gap"))
        well_formed = (
            {"skill", "requirement"} <= set(entry)
            and (
                (kind == {"not_applicable"} and has_text(value))
                or (kind == {"known_gap"} and type(value) is int and value > 0)
            )
        )
        if not well_formed:
            check(
                False,
                f"{STANDARD}: an exception needs skill, requirement and either "
                "a not_applicable reason or a known_gap issue number",
                repr(entry),
            )
            continue
        key = (entry["skill"], entry["requirement"])
        family = owners.get(key[0])
        if family is None or key[1] not in requirement_ids(standard["common"], family):
            check(False, f"{STANDARD}: exception names an unknown skill or requirement", " ".join(key))
        elif key in found:
            check(False, f"{STANDARD}: duplicate exception", " ".join(key))
        else:
            found[key] = entry
    return found


def require(exceptions: dict, skill: str, requirement: str, met: bool, detail: str = "") -> None:
    if (skill, requirement) not in exceptions:
        check(met, f"{skill} is missing {requirement}", detail)
    else:
        check(
            not met,
            f"{skill} has a stale exception for {requirement}",
            "the requirement is met, so delete the exception",
        )


def require_files(
    exceptions: dict, skill: Path, requirement: str, mapped: object, folder: str
) -> None:
    """A requirement met by the file or files the standard maps it to.

    An entry is a path, or path#Heading to require that section of the file too.
    """
    entries = mapped if isinstance(mapped, list) else [mapped] if mapped else []
    broken: list[str] = []
    for entry in entries:
        path, named, heading = entry.partition("#")
        if not (path.startswith(folder) and (skill / path).is_file()):
            broken.append(f"{path} is not a file under {folder}")
        elif named and not has_section(skill / path, heading):
            broken.append(f"{path} has no '{heading}' section")
    if broken:
        check(False, f"{skill.name} is missing {requirement}", f"mapped, but {'; '.join(broken)}")
        return
    require(exceptions, skill.name, requirement, bool(entries))


def check_outline(
    exceptions: dict, skill: Path, file: str, entries: list, prefix: str
) -> None:
    """The required headings of one file, in the order the standard states them."""
    headings = section_headings(frontmatter_free((skill / file).read_text(encoding="utf-8")))
    position = -1
    for entry in entries:
        pattern, optional, required_if = heading_spec(entry)
        if required_if:
            optional = not (skill / required_if).exists()
        requirement = f"{prefix}:{pattern}"
        matches = [i for i, heading in enumerate(headings) if re.fullmatch(pattern, heading)]
        if (skill.name, requirement) in exceptions:
            require(exceptions, skill.name, requirement, bool(matches))
            continue
        later = [i for i in matches if i > position]
        if later:
            position = later[0]
        if matches:
            check(bool(later), f"skills/{skill.name}/{file} has {requirement} out of order")
        elif not optional:
            check(False, f"skills/{skill.name}/{file} is missing {requirement}")


def frontmatter_free(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)


def banner_releases(skill: Path) -> list[tuple[str, str, str]]:
    """(tool, version, date) for each release line in the README banner, or none if it fails."""
    label = f"skills/{skill.name}/README.md"
    head: list[str] = []
    for line, language in markdown_lines((skill / "README.md").read_text(encoding="utf-8")):
        if language is None:
            if is_section_start(line):
                break
            head.append(line)
    block: list[str] = []
    if "> [!NOTE]" in head:
        for line in head[head.index("> [!NOTE]") + 1 :]:
            if not line.startswith(">"):
                break
            block.append(line[1:].strip())
    if not block:
        check(False, f"{label} has no version banner above its first section", BANNER_FORMAT)
        return []
    joined = " ".join(block)
    items = list(BANNER_ITEM.finditer(joined))
    first = re.match(r"\*\*(?P<tool>[^*]+) version:\*\* ", block[0])
    ok = bool(
        first
        and BANNER_ITEM.match(block[0], first.end())
        and len(items) == joined.count("verified against [")
        and all(
            item["label"].startswith(f"{first['tool']} ")
            and re.fullmatch(r"\d+(?:\.\d+)+", item["label"][len(first["tool"]) + 1 :])
            for item in items
        )
    )
    check(ok, f"{label} version banner is malformed", BANNER_FORMAT)
    if not ok:
        return []
    return sorted(
        (first["tool"], item["label"][len(first["tool"]) + 1 :], item["date"]) for item in items
    )


def check_basis(skill: Path) -> list[tuple[str, str, str]]:
    """The README banner, the Basis lines in SKILL.md, and their agreement."""
    label = f"skills/{skill.name}/SKILL.md"
    releases = banner_releases(skill)
    basis: list[tuple[str, str, str]] = []
    in_section = False
    for line, language in markdown_lines(frontmatter_free((skill / "SKILL.md").read_text(encoding="utf-8"))):
        if language is not None:
            continue
        in_section = in_section or is_section_start(line)
        if line.startswith("Basis:"):
            match = BASIS.fullmatch(line)
            check(
                bool(match) and not in_section,
                f"{label} has a malformed Basis line, or one below the first section",
                line,
            )
            if match:
                basis.append((match["tool"], match["version"], match["date"]))
    check(bool(basis), f"{label} has no Basis line above its first section")
    if releases and basis:
        check(
            sorted(basis) == releases,
            f"{label} Basis lines disagree with the README banner",
            f"banner {releases}, Basis {sorted(basis)}",
        )
    return releases


def is_older(match: re.Match, releases: list[tuple[str, str, str]]) -> bool:
    """Whether a reference file's basis is older than the skill's for the same line."""

    def key(version: str, date: str) -> tuple:
        return tuple(int(part) for part in version.split(".")), date

    same_tool = [(v, d) for tool, v, d in releases if tool == match["tool"]]
    major = match["version"].split(".")[0]
    same_line = [(v, d) for v, d in same_tool if v.split(".")[0] == major] or same_tool
    return bool(same_line) and key(match["version"], match["date"]) < max(key(v, d) for v, d in same_line)


def check_instructions(skill: Path, releases: list[tuple[str, str, str]]) -> None:
    """No verification history or over-long comment where an agent reads instructions."""
    for path in [skill / "SKILL.md", *sorted((skill / "references").rglob("*.md"))]:
        label = path.relative_to(ROOT).as_posix()
        reference = path != skill / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        problems: list[str] = []
        preamble = True
        open_string: str | None = None  # the delimiter of a multi-line string still open
        block_language: str | None = None
        for line, language in markdown_lines(text):
            if language != block_language:
                open_string, block_language = None, language
            if language is None:
                preamble = preamble and not is_section_start(line)
                if reference and re.match(r"\W*Basis:", line):
                    match = BASIS.fullmatch(line)
                    if not (match and line.startswith("> ") and preamble):
                        problems.append(f"basis line must be '> Basis: ...' above the first section: {line}")
                    elif releases and not is_older(match, releases):
                        problems.append(f"basis line is not older than the skill's; remove it: {line}")
                    continue
                if reference and not preamble:
                    continue
            else:
                code, open_string = outside_multiline_strings(line, language, open_string)
                comment = code_comment(code, language)
                if len(comment) > MAX_COMMENT:
                    problems.append(f"code comment of {len(comment)} characters: {comment[:60]}...")
            if HISTORY.search(line) and not (not reference and BASIS.fullmatch(line)):
                problems.append(f"verification note: {line.strip()[:80]}")
        for problem in problems:
            check(False, label, problem)
        check(True, label)


def prose_sentences(text: str) -> set[str]:
    """Normalized prose sentences long enough to count as a copy of one another."""
    blocks: list[str] = []
    current: list[str] = []

    def flush() -> None:
        blocks.append(" ".join(current))
        current.clear()

    for line, language in markdown_lines(text):
        stripped = re.sub(r"^\s*(?:>\s?)+", "", line).strip()
        if language is not None or not stripped or stripped.startswith("[!"):
            flush()
        elif stripped.startswith("|"):
            flush()
            blocks.extend(stripped.strip("|").split("|"))
        elif item := re.match(r"(?:[-*+]|\d+\.|#{1,6})\s+", stripped):
            flush()
            current.append(stripped[item.end() :])
        else:
            current.append(stripped)
    flush()

    sentences: set[str] = set()
    for block in blocks:
        plain = re.sub(r"[*_`<>]", "", re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", block))
        for sentence in re.split(r"(?<=[.!?])\s+", plain):
            sentence = " ".join(sentence.split()).rstrip(".!?:").lower()
            # A bare URL has no spaces and is a link, not a sentence.
            if len(sentence) >= MIN_SHARED_SENTENCE and " " in sentence:
                sentences.add(sentence)
    return sentences


def check_duplication(skill: Path, description: object) -> None:
    agent_text = prose_sentences(str(description))
    for path in [skill / "SKILL.md", *sorted((skill / "references").rglob("*.md"))]:
        agent_text |= prose_sentences(frontmatter_free(path.read_text(encoding="utf-8")))
    shared = prose_sentences((skill / "README.md").read_text(encoding="utf-8")) & agent_text
    for sentence in sorted(shared):
        check(False, f"skills/{skill.name}/README.md repeats SKILL.md or a reference", sentence)
    check(not shared, f"skills/{skill.name}/README.md duplication")


def check_family_skill(
    common: dict, family: dict, skill: Path, mapping: dict, exceptions: dict
) -> None:
    name = skill.name
    try:
        metadata, _ = frontmatter(skill / "SKILL.md")
    except ValueError as error:
        check(False, f"skills/{name}/SKILL.md", str(error))
        return
    for key in common["frontmatter"]:
        value = metadata.get(key)
        wanted = common["license"] if key == "license" else None
        require(
            exceptions,
            name,
            f"frontmatter:{key}",
            has_text(value) and wanted in (None, value),
            f"must be {wanted}" if wanted else "",
        )
    for file in common["files"]:
        require(exceptions, name, f"file:{file}", (skill / file).is_file())
    if "evals" in family:
        require(exceptions, name, "evals", (skill / family["evals"]).is_file(), family["evals"])

    for key, known in (
        ("topics", family.get("topics", [])),
        ("scripts", family.get("script_roles", [])),
        ("files", family.get("required_files", [])),
    ):
        unknown = set(mapping.get(key, {})) - set(known)
        check(not unknown, f"{STANDARD}: {name} maps unknown {key}", ", ".join(sorted(unknown)))
    for topic in family.get("topics", []):
        require_files(exceptions, skill, f"topic:{topic}", mapping.get("topics", {}).get(topic), "references/")
    for role in family.get("script_roles", []):
        require_files(exceptions, skill, f"script:{role}", mapping.get("scripts", {}).get(role), "scripts/")
    for role in family.get("required_files", []):
        require_files(exceptions, skill, f"file:{role}", mapping.get("files", {}).get(role), "references/")

    check_outline(exceptions, skill, "SKILL.md", family["skill_headings"], "heading")
    if (skill / "README.md").is_file():
        check_outline(exceptions, skill, "README.md", common["readme_headings"], "readme-heading")
        check_instructions(skill, check_basis(skill))
        check_duplication(skill, metadata.get("description", ""))


def validate_standards() -> None:
    standard = yaml.safe_load((ROOT / STANDARD).read_text(encoding="utf-8"))
    common, families = standard["common"], standard["families"]
    maps = standard.get("skills") or {}
    owners = {name: family for family in families.values() for name in family["skills"]}
    exceptions = load_exceptions(standard, owners)
    unknown = set(maps) - set(owners)
    check(not unknown, f"{STANDARD}: maps a skill that is in no family", ", ".join(sorted(unknown)))

    for family_name, family in families.items():
        present = {path.parent.name for path in (ROOT / "skills").glob(f"{family_name}-*/SKILL.md")}
        check(
            present == set(family["skills"]),
            f"{STANDARD}: {family_name} skill list drift",
            f"expected {sorted(present)}, listed {sorted(family['skills'])}",
        )
        if not family["enforced"]:
            notes.append(f"NOT ENFORCED {family_name} family (#{family['tracking_issue']})")
            continue
        for name in family["skills"]:
            if name in present:
                check_family_skill(common, family, ROOT / "skills" / name, maps.get(name, {}), exceptions)

    for (skill, requirement), entry in exceptions.items():
        if "known_gap" not in entry:
            continue
        # An unenforced family is not checked, but a gap it has since closed should show.
        closed = not owners[skill]["enforced"] and requirement.startswith("file:")
        closed = closed and (ROOT / "skills" / skill / requirement.removeprefix("file:")).is_file()
        state = "CLOSED GAP, delete its exception:" if closed else "KNOWN GAP"
        notes.append(f"{state} {skill} {requirement} (#{entry['known_gap']})")


def validate_discovery() -> None:
    discovered_topologies = {
        path.name for path in (ROOT / "agents").glob("*-topology") if path.is_dir()
    }
    check(
        discovered_topologies == set(TOPOLOGIES),
        "topology validator configuration drift",
        f"expected {sorted(TOPOLOGIES)}, found {sorted(discovered_topologies)}",
    )
    # opencode-samples holds sample configs for readers, not a topology harness.
    discovered_harnesses = {
        path.name
        for path in (ROOT / "harness").glob("opencode*")
        if path.is_dir() and path.name != "opencode-samples"
    }
    configured_harnesses = {topology.harness for topology in TOPOLOGIES.values()}
    check(
        discovered_harnesses == configured_harnesses,
        "harness validator configuration drift",
        f"expected {sorted(configured_harnesses)}, found {sorted(discovered_harnesses)}",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="refresh generated roster, inventory, and install blocks",
    )
    args = parser.parse_args()

    validate_discovery()
    for topology in TOPOLOGIES.values():
        try:
            validate_topology(topology, args.write)
        except (OSError, ValueError, yaml.YAMLError) as error:
            failures.append(f"{topology.name}: {error}")
    try:
        validate_specialists(args.write)
    except (OSError, ValueError, yaml.YAMLError) as error:
        failures.append(f"domain specialists: {error}")
    try:
        validate_skills()
    except (OSError, ValueError, yaml.YAMLError) as error:
        failures.append(f"skills: {error}")
    try:
        validate_manifests()
    except (OSError, ValueError) as error:
        failures.append(f"manifests: {error}")
    try:
        validate_standards()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, re.error, yaml.YAMLError) as error:
        failures.append(f"skill standards: {type(error).__name__}: {error}")

    print(f"artifact-sync: {checks_run} checks")
    for note in notes:
        print(note)
    if failures:
        print(f"\n{len(failures)} FAILED:\n")
        for failure in failures:
            print(f"  - {failure}")
        if args.write:
            print("\nno documentation was changed")
        return 1
    if args.write:
        errors = flush_writes(pending_writes)
        if errors:
            print("\n".join(f"  - {error}" for error in errors))
            print("\nno documentation was changed")
            return 1
        print("generated documentation blocks refreshed")
    else:
        print("all clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
