import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from unittest import mock

from scripts import release
from scripts.release import ReleaseError, build_release, label_problem, next_version, plan_release, stamp_installer


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class NextVersionTests(unittest.TestCase):
    def test_first_release_is_one_zero_zero(self):
        self.assertEqual(next_version([]), "1.0.0")
        self.assertEqual(next_version(["not-a-version", "v1.0"], ["release:major"]), "1.0.0")

    def test_patch_is_the_default_bump(self):
        self.assertEqual(next_version(["v1.2.3"]), "1.2.4")
        self.assertEqual(next_version(["v1.2.3"], ["documentation"]), "1.2.4")

    def test_minor_resets_patch(self):
        self.assertEqual(next_version(["v1.2.3"], ["release:minor"]), "1.3.0")

    def test_major_resets_minor_and_patch(self):
        self.assertEqual(next_version(["v1.2.3"], ["release:major"]), "2.0.0")

    def test_highest_label_wins(self):
        self.assertEqual(next_version(["v1.2.3"], ["release:patch", "release:minor"]), "1.3.0")

    def test_latest_tag_is_compared_numerically(self):
        self.assertEqual(next_version(["v1.9.0", "v1.10.0", "v1.2.0"]), "1.10.1")


class PlanReleaseTests(unittest.TestCase):
    """The version covers every change since the last release, not only the last one merged."""

    tags = ["v2.0.8"]

    def test_only_none_changes_publish_nothing(self):
        self.assertIsNone(plan_release(self.tags, [["release:none"], ["release:none", "documentation"]]))

    def test_no_change_since_the_last_release_publishes_nothing(self):
        self.assertIsNone(plan_release(self.tags, []))

    def test_an_earlier_minor_is_not_lost(self):
        for last in ("release:patch", "release:none"):
            with self.subTest(last=last):
                self.assertEqual(plan_release(self.tags, [[last], ["release:minor"]]), "2.1.0")

    def test_a_change_without_a_label_is_a_patch_even_next_to_none(self):
        self.assertEqual(plan_release(self.tags, [["release:none"], []]), "2.0.9")

    def test_reads_the_labels_of_every_commit_since_the_last_release(self):
        labels = {"b": ["release:patch"], "a": ["release:minor"]}
        with mock.patch.object(release, "commits_since", return_value=["b", "a"]) as commits:
            with mock.patch.object(release, "commit_labels", side_effect=lambda repository, commit: labels[commit]):
                self.assertEqual(release.plan("owner/repo", "b", ["v2.0.7", "v2.0.8"]), "2.1.0")
        commits.assert_called_once_with("v2.0.8", "b")

    def test_a_failed_label_lookup_stops_the_release(self):
        with mock.patch.object(release.subprocess, "run", side_effect=release.subprocess.CalledProcessError(1, "gh", stderr="HTTP 502")):
            with self.assertRaisesRegex(ReleaseError, "HTTP 502"):
                release.commit_labels("owner/repo", "a")


class LabelCheckTests(unittest.TestCase):
    def test_exactly_one_release_label_passes(self):
        for label in ("release:major", "release:minor", "release:patch", "release:none"):
            with self.subTest(label=label):
                self.assertIsNone(label_problem(["documentation", label]))

    def test_none_or_several_fail(self):
        self.assertIn("no release label", label_problem(["documentation"]))
        self.assertIn("release:minor, release:none", label_problem(["release:none", "release:minor"]))

    def test_an_unknown_release_label_fails(self):
        self.assertIn("release:beta", label_problem(["release:beta", "release:patch"]))


class WorkflowTests(unittest.TestCase):
    def read(self, path):
        return (REPOSITORY_ROOT / path).read_text(encoding="utf-8")

    def test_release_uses_the_plan_and_never_hides_a_failed_lookup(self):
        workflow = self.read(".github/workflows/release.yml")

        self.assertIn("python scripts/release.py plan", workflow)
        self.assertNotIn("|| true", workflow)

    def test_label_check_reruns_when_labels_change(self):
        workflow = self.read(".github/workflows/release-label.yml")

        self.assertIn("types: [opened, reopened, synchronize, labeled, unlabeled]", workflow)
        self.assertIn("scripts/release.py check-labels", workflow)

    def test_dependabot_updates_publish_nothing(self):
        self.assertIn("- release:none", self.read(".github/dependabot.yml"))


class StampTests(unittest.TestCase):
    def test_stamps_version_and_checksum(self):
        stamped = stamp_installer("VERSION = None  # x\nARCHIVE_SHA256 = None\n", "1.2.3", "abc")
        self.assertEqual(stamped, 'VERSION = "1.2.3"\nARCHIVE_SHA256 = "abc"\n')

    def test_rejects_template_without_placeholders(self):
        with self.assertRaises(ReleaseError):
            stamp_installer('VERSION = "1.0.0"\nARCHIVE_SHA256 = None\n', "1.2.3", "abc")


class BuildReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def build(self, name):
        return build_release(REPOSITORY_ROOT, "1.2.3", self.root / name)

    def test_assets_are_consistent(self):
        archive, installer, sums = self.build("dist")
        archive_sha256 = hashlib.sha256(archive.read_bytes()).hexdigest()
        installer_text = installer.read_text(encoding="utf-8")
        self.assertIn('VERSION = "1.2.3"', installer_text)
        self.assertIn(f'ARCHIVE_SHA256 = "{archive_sha256}"', installer_text)
        expected_sums = (
            f"{archive_sha256}  {archive.name}\n"
            f"{hashlib.sha256(installer.read_bytes()).hexdigest()}  install.py\n"
        )
        self.assertEqual(sums.read_text(encoding="utf-8"), expected_sums)

    def test_archive_holds_the_pack_under_one_folder(self):
        archive, _, _ = self.build("dist")
        with zipfile.ZipFile(archive) as opened:
            names = opened.namelist()
        self.assertTrue(all(name.startswith("ai-intent-to-proof-1.2.3/") for name in names))
        for required in ("AGENTS.md", "ACKNOWLEDGEMENTS.md", "LICENSE", "hooks/delivery_gate.py", "knowledge/intake.md", "scripts/knowledge_adapters.py", "skills/README.md"):
            self.assertIn(f"ai-intent-to-proof-1.2.3/{required}", names)
        self.assertFalse(any("__pycache__" in name or name.endswith(".pyc") for name in names))
        self.assertFalse(any("/tests/" in name or name.endswith("/install.py") for name in names))

    def test_rebuild_produces_identical_bytes(self):
        first = self.build("first")
        second = self.build("second")
        for left, right in zip(first, second):
            self.assertEqual(left.read_bytes(), right.read_bytes(), left.name)

    def test_rejects_invalid_version(self):
        with self.assertRaises(ReleaseError):
            build_release(REPOSITORY_ROOT, "v1.2", self.root / "dist")


if __name__ == "__main__":
    unittest.main()
