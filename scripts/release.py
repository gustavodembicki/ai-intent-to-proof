#!/usr/bin/env python3
"""Decide whether to release, compute the next version, and build the release assets.

Assets: a deterministic zip of the pack, an ``install.py`` stamped with the version and
the zip's SHA-256, and a ``SHA256SUMS`` file covering both.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

PACKAGE_NAME = "ai-intent-to-proof"
INCLUDED_FILES = ("ACKNOWLEDGEMENTS.md", "AGENTS.md", "LICENSE", "README.md")
INCLUDED_DIRECTORIES = ("docs", "hooks", "knowledge", "scripts", "skills")
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
BUMP_LABELS = {"release:major": 0, "release:minor": 1, "release:patch": 2}
NO_RELEASE_LABEL = "release:none"
RELEASE_LABELS = (*BUMP_LABELS, NO_RELEASE_LABEL)
FIRST_VERSION = (1, 0, 0)
TAG_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
STAMP_PATTERNS = {
    "VERSION": re.compile(r"^VERSION = None\b.*$", re.MULTILINE),
    "ARCHIVE_SHA256": re.compile(r"^ARCHIVE_SHA256 = None\b.*$", re.MULTILINE),
}


class ReleaseError(RuntimeError):
    pass


def latest_version(tags):
    versions = [tuple(map(int, match.groups())) for tag in tags if (match := TAG_PATTERN.match(tag.strip()))]
    return max(versions) if versions else None


def next_version(tags, labels=()):
    """Return the next semantic version: major, minor or patch label, patch by default."""
    current = latest_version(tags)
    if current is None:
        return "{}.{}.{}".format(*FIRST_VERSION)
    positions = [BUMP_LABELS[label.strip()] for label in labels if label.strip() in BUMP_LABELS]
    position = min(positions) if positions else BUMP_LABELS["release:patch"]
    bumped = list(current)
    bumped[position] += 1
    for index in range(position + 1, 3):
        bumped[index] = 0
    return "{}.{}.{}".format(*bumped)


def plan_release(tags, changes):
    """The next version for the labels of each change since the last release, or None to publish nothing.

    A change without a release label is a patch; only changes all labeled release:none publish nothing.
    """
    bumps = []
    for labels in changes:
        bump = [label for label in labels if label in BUMP_LABELS]
        if not bump and NO_RELEASE_LABEL not in labels:
            bump = ["release:patch"]
        bumps.extend(bump)
    return next_version(tags, bumps) if bumps else None


def run(command):
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout
    except subprocess.CalledProcessError as error:
        raise ReleaseError(f"{' '.join(command)}: {(error.stderr or '').strip()}") from error


def commits_since(tag, commit):
    """The commits merged to the branch after the tag, newest first."""
    return run(["git", "rev-list", "--first-parent", f"{tag}..{commit}" if tag else commit]).split()


def commit_labels(repository, commit):
    """The labels of the pull requests that brought the commit in; a failed lookup is an error, never a guess."""
    pulls = json.loads(run(["gh", "api", f"repos/{repository}/commits/{commit}/pulls"]))
    return [label["name"] for pull in pulls if pull.get("merged_at") for label in pull["labels"]]


def plan(repository, commit, tags):
    latest = latest_version(tags)
    changes = []
    for sha in commits_since("v{}.{}.{}".format(*latest) if latest else None, commit):
        labels = commit_labels(repository, sha)
        print(f"{sha[:7]}: {', '.join(labels) or 'no label'}", file=sys.stderr)
        changes.append(labels)
    return plan_release(tags, changes)


def label_problem(labels):
    """Why the labels do not choose one release, or None when they do."""
    found = sorted({label for label in labels if label.startswith("release:")})
    choose = f"Add exactly one of {', '.join(RELEASE_LABELS)}; docs/development.md#releases says which."
    if not found:
        return f"This pull request has no release label. {choose}"
    unknown = [label for label in found if label not in RELEASE_LABELS]
    if unknown:
        return f"Unknown release label: {', '.join(unknown)}. {choose}"
    if len(found) > 1:
        return f"This pull request has several release labels: {', '.join(found)}. {choose}"
    return None


def package_files(source_root):
    source_root = Path(source_root)
    files = []
    for name in INCLUDED_FILES:
        path = source_root / name
        if not path.is_file():
            raise ReleaseError(f"Missing release file: {path}")
        files.append(path)
    for name in INCLUDED_DIRECTORIES:
        directory = source_root / name
        if not directory.is_dir():
            raise ReleaseError(f"Missing release directory: {directory}")
        files.extend(
            path
            for path in directory.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in IGNORED_SUFFIXES
        )
    return sorted(files, key=lambda path: path.relative_to(source_root).as_posix())


def build_archive(source_root, version, output_path):
    source_root = Path(source_root)
    prefix = f"{PACKAGE_NAME}-{version}"
    with zipfile.ZipFile(output_path, "w") as archive:
        for path in package_files(source_root):
            info = zipfile.ZipInfo(f"{prefix}/{path.relative_to(source_root).as_posix()}", ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)


def stamp_installer(template, version, archive_sha256):
    values = {"VERSION": version, "ARCHIVE_SHA256": archive_sha256}
    for name, pattern in STAMP_PATTERNS.items():
        template, count = pattern.subn(f'{name} = "{values[name]}"', template)
        if count != 1:
            raise ReleaseError(f"Installer template must define exactly one '{name} = None' line")
    return template


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_release(source_root, version, output_directory):
    if not VERSION_PATTERN.match(version):
        raise ReleaseError(f"Version must be MAJOR.MINOR.PATCH: {version}")
    source_root = Path(source_root)
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)

    archive_path = output_directory / f"{PACKAGE_NAME}-{version}.zip"
    build_archive(source_root, version, archive_path)
    archive_sha256 = sha256_file(archive_path)

    template = (source_root / "install.py").read_text(encoding="utf-8")
    installer_path = output_directory / "install.py"
    installer_path.write_bytes(stamp_installer(template, version, archive_sha256).encode("utf-8"))

    sums = "".join(f"{sha256_file(path)}  {path.name}\n" for path in (archive_path, installer_path))
    sums_path = output_directory / "SHA256SUMS"
    sums_path.write_bytes(sums.encode("utf-8"))
    return archive_path, installer_path, sums_path


def parse_arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    plan_parser = commands.add_parser("plan", help="Decide the release from every pull request merged since the last one.")
    plan_parser.add_argument("--repository", required=True, help="OWNER/NAME on GitHub.")
    plan_parser.add_argument("--commit", required=True, help="The commit to release.")
    plan_parser.add_argument("--tags", default="", help="Existing tags, one per line.")

    labels_parser = commands.add_parser("check-labels", help="Fail unless there is exactly one release label.")
    labels_parser.add_argument("--labels", required=True, help="Pull request labels, as a JSON list.")

    build_parser = commands.add_parser("build", help="Build the release assets.")
    build_parser.add_argument("--version", required=True)
    build_parser.add_argument("--output", type=Path, required=True)
    build_parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    return parser.parse_args(argv)


def main(argv=None):
    arguments = parse_arguments(argv)
    try:
        if arguments.command == "plan":
            version = plan(arguments.repository, arguments.commit, arguments.tags.splitlines())
            print(f"skip=false\nversion={version}" if version else "skip=true")
        elif arguments.command == "check-labels":
            problem = label_problem(json.loads(arguments.labels))
            if problem:
                raise ReleaseError(problem)
            print("Exactly one release label.")
        else:
            for path in build_release(arguments.source, arguments.version, arguments.output):
                print(path)
    except (ReleaseError, OSError, UnicodeError) as error:
        print(f"Release failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
