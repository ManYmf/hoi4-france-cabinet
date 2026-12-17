"""Make the player ZIP from a checked-out release directory, without installing the mod."""

from __future__ import annotations

import codecs
import hashlib
import io
import tempfile
import zipfile
from pathlib import Path

from build import DIST, HERE, SLUG, VERSION, descriptor
from clause import parse

ARCHIVE = HERE / "dist" / f"HOI4-France-Cabinet-1936-{VERSION}.zip"
LICENSE = HERE / "LICENSE"
LANGUAGES = ("english", "simp_chinese")
MOD_FILES = {
    "descriptor.mod",
    "common/on_actions/fcb_daily.txt",
    "common/on_actions/hcb_daily.txt",
    "common/decisions/hcb_controls.txt",
    "common/decisions/categories/hcb_category.txt",
    "common/scripted_localisation/hcb_panel.txt",
    *(
        f"common/scripted_{kind}/hcb_{name}.txt"
        for kind in ("triggers", "effects")
        for name in ("common", "research", "usa", "sov", "chi", "prc", "jap", "eng")
    ),
    "common/dynamic_modifiers/fcb_agency.txt",
    "common/decisions/fcb_controls.txt",
    "common/decisions/categories/fcb_category.txt",
    "common/scripted_localisation/fcb_panel.txt",
    *(f"common/scripted_triggers/fcb_{name}.txt" for name in ("context", "focus", "research")),
    *(
        f"common/scripted_effects/fcb_{name}.txt"
        for name in ("core", "economy", "focus", "politics", "research", "agency")
    ),
    *(f"localisation/{lang}/fcb_l_{lang}.yml" for lang in LANGUAGES),
}
MANIFEST = {f"{SLUG}.mod", *(f"{SLUG}/{p}" for p in MOD_FILES)}


def collect(source: Path, license_path: Path) -> dict[str, bytes]:
    """Check all paths and the launcher entry before writing any part of a ZIP."""
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Expected a release directory")
    paths = {}
    for item in source.rglob("*"):
        name = item.relative_to(source).as_posix()
        if item.is_symlink():
            raise ValueError(f"Symlinks are not allowed in release: {name}")
        if item.is_file():
            paths[name] = item
    if paths.keys() != MANIFEST:
        raise ValueError(f"Unexpected or missing release files: {sorted(paths.keys() ^ MANIFEST)}")
    entries = {name: item.read_bytes() for name, item in paths.items()}
    for name, external in ((f"{SLUG}.mod", True), (f"{SLUG}/descriptor.mod", False)):
        if entries[name] != descriptor(external).encode("utf-8"):
            raise ValueError(f"Invalid or outdated mod descriptor: {name}")
    for lang in LANGUAGES:
        name = f"{SLUG}/localisation/{lang}/fcb_l_{lang}.yml"
        if not entries[name].startswith(codecs.BOM_UTF8 + f"l_{lang}:\n".encode()):
            raise ValueError(f"Invalid localisation BOM or language header: {name}")
    for name, data in entries.items():
        if not data or b"\r" in data or b"\x00" in data:
            raise ValueError(f"Expected non-empty LF text in {name}")
        text = data.decode("utf-8-sig")
        if name.endswith(".txt") and not parse(text):
            raise ValueError(f"Empty script: {name}")
    if not license_path.is_file() or license_path.is_symlink():
        raise ValueError("Expected the MIT LICENSE file")
    license_text = license_path.read_bytes()
    if not license_text.startswith(b"MIT License\n") or b"Copyright (c)" not in license_text:
        raise ValueError("Missing MIT notice")
    entries[f"{SLUG}/LICENSE"] = license_text
    return entries


def pack(source: Path, output: Path, license_path: Path) -> str:
    """Create a deterministic archive and return its SHA-256 digest."""
    entries = collect(source, license_path)
    if (
        output.resolve().is_relative_to(source.resolve())
        or output.resolve() == license_path.resolve()
    ):
        raise ValueError("Choose an archive path outside the release directory and LICENSE")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 15, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(
                info, entries[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
            )
    with zipfile.ZipFile(buffer) as archive:
        if archive.namelist() != sorted(entries) or any(
            archive.read(name) != data for name, data in entries.items()
        ):
            raise ValueError("Archive content verification failed")
    payload = buffer.getvalue()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        staged = Path(staging) / "mod.zip"
        staged.write_bytes(payload)
        staged.replace(output)
    return hashlib.sha256(payload).hexdigest()


if __name__ == "__main__":
    print(pack(DIST, ARCHIVE, LICENSE), ARCHIVE.name)
