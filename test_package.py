"""Contract tests for package_mod.pack."""

from __future__ import annotations

import hashlib
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path, PurePosixPath

from package_mod import pack

PROJECT_ROOT = Path(__file__).resolve().parent
RELEASE_DIR = PROJECT_ROOT / "release"
LICENSE_PATH = PROJECT_ROOT / "LICENSE"

MOD_ID = "fra_cabinet_1936"
OUTER_MOD = f"{MOD_ID}.mod"
LICENSE_ENTRY = f"{MOD_ID}/LICENSE"

ORIGINAL_RELEASE_FILES = frozenset(
    {
        OUTER_MOD,
        f"{MOD_ID}/descriptor.mod",
        f"{MOD_ID}/common/on_actions/fcb_daily.txt",
        f"{MOD_ID}/common/scripted_triggers/fcb_research.txt",
        f"{MOD_ID}/common/scripted_triggers/fcb_focus.txt",
        f"{MOD_ID}/common/scripted_triggers/fcb_context.txt",
        f"{MOD_ID}/common/scripted_localisation/fcb_panel.txt",
        f"{MOD_ID}/common/decisions/fcb_controls.txt",
        f"{MOD_ID}/common/decisions/categories/fcb_category.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_research.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_politics.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_focus.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_economy.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_core.txt",
        f"{MOD_ID}/common/scripted_effects/fcb_agency.txt",
        f"{MOD_ID}/common/dynamic_modifiers/fcb_agency.txt",
        f"{MOD_ID}/localisation/english/fcb_l_english.yml",
        f"{MOD_ID}/localisation/simp_chinese/fcb_l_simp_chinese.yml",
    }
)
HCB_COUNTRY_STEMS = ("common", "research", "usa", "sov", "chi", "prc", "jap", "eng")
HCB_SINGLE_FILES = frozenset(
    {
        f"{MOD_ID}/common/on_actions/hcb_daily.txt",
        f"{MOD_ID}/common/decisions/hcb_controls.txt",
        f"{MOD_ID}/common/decisions/categories/hcb_category.txt",
        f"{MOD_ID}/common/scripted_localisation/hcb_panel.txt",
    }
)
EXPECTED_RELEASE_FILES = (
    ORIGINAL_RELEASE_FILES
    | HCB_SINGLE_FILES
    | frozenset(
        f"{MOD_ID}/common/scripted_effects/hcb_{country}.txt" for country in HCB_COUNTRY_STEMS
    )
    | frozenset(
        f"{MOD_ID}/common/scripted_triggers/hcb_{country}.txt" for country in HCB_COUNTRY_STEMS
    )
)
EXPECTED_ZIP_ENTRIES = EXPECTED_RELEASE_FILES | frozenset({LICENSE_ENTRY})
LOCALISATION_FILES = (
    f"{MOD_ID}/localisation/english/fcb_l_english.yml",
    f"{MOD_ID}/localisation/simp_chinese/fcb_l_simp_chinese.yml",
)

EXPECTED_OUTER_MOD_PATH = b'path="mod/fra_cabinet_1936"'
UTF8_BOM = b"\xef\xbb\xbf"
SENTINEL_BYTES = b"PK\x03\x04existing-install-target-must-remain-untouched"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
DESCRIPTOR_VERSION_RE = re.compile(rb'\bversion\s*=\s*"([^"]+)"')


def release_file_names(root: Path) -> set[str]:
    """Return POSIX-style relative paths for all files below root."""
    return {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}


class PackContractTests(unittest.TestCase):
    """Verify the public packaging contract without modifying fixtures."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory(prefix="fcb-pack-test-")
        self.addCleanup(self._temp_dir.cleanup)
        self.tmp_path = Path(self._temp_dir.name)
        self.output = self.tmp_path / "fra_cabinet_1936-install.zip"

    def _copy_release(self) -> None:
        # copytree propagates Windows read-only directory attributes even with
        # copy_function=copyfile. Give each mutation a fresh, writable tree.
        self.source_copy = Path(tempfile.mkdtemp(prefix="release-", dir=self.tmp_path))
        for name in release_file_names(RELEASE_DIR):
            target = self.source_copy / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RELEASE_DIR / name, target)

    def _write_existing_output(self) -> None:
        self.output.write_bytes(SENTINEL_BYTES)

    def _assert_rejected_preserving_output(self) -> None:
        before = self.output.read_bytes()
        with self.assertRaises(ValueError):
            pack(self.source_copy, self.output, LICENSE_PATH)
        self.assertEqual(self.output.read_bytes(), before)

    def test_project_release_fixture_has_thirty_eight_expected_files(self) -> None:
        self.assertTrue(RELEASE_DIR.is_dir())
        self.assertTrue(LICENSE_PATH.is_file())
        self.assertEqual(len(EXPECTED_RELEASE_FILES), 38)
        self.assertEqual(
            release_file_names(RELEASE_DIR),
            set(EXPECTED_RELEASE_FILES),
        )

    def test_pack_returns_lowercase_sha256_of_created_zip(self) -> None:
        digest = pack(RELEASE_DIR, self.output, LICENSE_PATH)

        self.assertTrue(self.output.is_file())
        self.assertIsInstance(digest, str)
        self.assertRegex(digest, SHA256_RE)
        self.assertEqual(digest, digest.lower())
        self.assertEqual(
            digest,
            hashlib.sha256(self.output.read_bytes()).hexdigest(),
        )

    def test_archive_contains_exactly_release_files_plus_license(self) -> None:
        pack(RELEASE_DIR, self.output, LICENSE_PATH)

        with zipfile.ZipFile(self.output) as archive:
            self.assertIsNone(archive.testzip())
            names = archive.namelist()

            self.assertEqual(len(names), 39)
            self.assertEqual(len(names), len(set(names)))
            self.assertEqual(set(names), set(EXPECTED_ZIP_ENTRIES))

            for name in names:
                with self.subTest(entry=name):
                    self.assertFalse(name.endswith("/"))
                    self.assertNotIn("\\", name)
                    self.assertFalse(name.startswith("/"))
                    self.assertNotIn("..", PurePosixPath(name).parts)
                    self.assertFalse(name.startswith("release/"))
                    self.assertEqual(name, PurePosixPath(name).as_posix())

            for relative_name in sorted(EXPECTED_RELEASE_FILES):
                with self.subTest(file=relative_name):
                    self.assertEqual(
                        archive.read(relative_name),
                        (RELEASE_DIR / relative_name).read_bytes(),
                    )

            self.assertEqual(
                archive.read(LICENSE_ENTRY),
                LICENSE_PATH.read_bytes(),
            )

    def test_same_inputs_produce_byte_identical_archives(self) -> None:
        first_output = self.tmp_path / "first.zip"
        second_output = self.tmp_path / "second.zip"

        first_digest = pack(RELEASE_DIR, first_output, LICENSE_PATH)
        second_digest = pack(RELEASE_DIR, second_output, LICENSE_PATH)

        self.assertEqual(
            first_output.read_bytes(),
            second_output.read_bytes(),
        )
        self.assertEqual(first_digest, second_digest)

    def test_unexpected_file_is_rejected_and_preserves_existing_output(self) -> None:
        extra_files = (
            "unexpected-top-level.txt",
            f"{MOD_ID}/common/fcb_unexpected.txt",
        )

        for relative_extra in extra_files:
            with self.subTest(extra=relative_extra):
                self._copy_release()
                extra_file = self.source_copy / relative_extra
                extra_file.parent.mkdir(parents=True, exist_ok=True)
                extra_file.write_bytes(b"unexpected\n")
                self._write_existing_output()
                self._assert_rejected_preserving_output()

    def test_missing_release_entry_is_rejected_and_preserves_existing_output(
        self,
    ) -> None:
        missing_entries = (
            OUTER_MOD,
            f"{MOD_ID}/descriptor.mod",
            f"{MOD_ID}/common/scripted_effects/fcb_core.txt",
            f"{MOD_ID}/common/scripted_effects/fcb_agency.txt",
            f"{MOD_ID}/common/dynamic_modifiers/fcb_agency.txt",
            f"{MOD_ID}/localisation/english/fcb_l_english.yml",
        )

        for relative_entry in missing_entries:
            with self.subTest(missing=relative_entry):
                self._copy_release()
                entry = self.source_copy / relative_entry
                self.assertTrue(entry.is_file())
                entry.unlink()
                self._write_existing_output()
                self._assert_rejected_preserving_output()

    def test_missing_hcb_country_trigger_or_effect_is_rejected_and_preserves_existing_output(
        self,
    ) -> None:
        for country in HCB_COUNTRY_STEMS:
            for folder in ("scripted_effects", "scripted_triggers"):
                relative_entry = f"{MOD_ID}/common/{folder}/hcb_{country}.txt"
                with self.subTest(country=country, folder=folder):
                    self._copy_release()
                    entry = self.source_copy / relative_entry
                    self.assertTrue(entry.is_file())
                    entry.unlink()
                    self._write_existing_output()
                    self._assert_rejected_preserving_output()

    def test_wrong_outer_mod_path_is_rejected_and_preserves_existing_output(
        self,
    ) -> None:
        self._copy_release()
        mod_file = self.source_copy / OUTER_MOD
        original = mod_file.read_bytes()
        self.assertIn(EXPECTED_OUTER_MOD_PATH, original)

        wrong_path = b'path="mod/not_fra_cabinet_1936"'
        mod_file.write_bytes(original.replace(EXPECTED_OUTER_MOD_PATH, wrong_path, 1))
        self.assertNotEqual(mod_file.read_bytes(), original)

        self._write_existing_output()
        self._assert_rejected_preserving_output()

    def test_mismatched_descriptor_version_is_rejected_and_preserves_existing_output(
        self,
    ) -> None:
        self._copy_release()
        descriptor = self.source_copy / MOD_ID / "descriptor.mod"
        original = descriptor.read_bytes()
        match = DESCRIPTOR_VERSION_RE.search(original)
        self.assertIsNotNone(match)
        current_version = match.group(1).decode("utf-8")

        components = current_version.split(".")
        for index in range(len(components) - 1, -1, -1):
            if components[index].isdigit():
                components[index] = str(int(components[index]) + 1)
                break
        else:
            components.append("1")
        mismatched_version = ".".join(components)
        self.assertNotEqual(mismatched_version, current_version)

        descriptor.write_bytes(
            original[: match.start(1)]
            + mismatched_version.encode("utf-8")
            + original[match.end(1) :]
        )
        self.assertNotEqual(descriptor.read_bytes(), original)

        self._write_existing_output()
        self._assert_rejected_preserving_output()

    def test_damaged_localisation_bom_is_rejected_and_preserves_existing_output(
        self,
    ) -> None:
        corruptions = (
            ("missing", lambda data: data[len(UTF8_BOM) :]),
            (
                "malformed",
                lambda data: b"\xef\xbb\x00" + data[len(UTF8_BOM) :],
            ),
        )

        for relative_name in LOCALISATION_FILES:
            for variant, corrupt in corruptions:
                with self.subTest(file=relative_name, variant=variant):
                    self._copy_release()
                    localisation = self.source_copy / relative_name
                    original = localisation.read_bytes()
                    self.assertTrue(original.startswith(UTF8_BOM))

                    damaged = corrupt(original)
                    self.assertNotEqual(damaged, original)
                    localisation.write_bytes(damaged)

                    self._write_existing_output()
                    self._assert_rejected_preserving_output()


if __name__ == "__main__":
    unittest.main()
