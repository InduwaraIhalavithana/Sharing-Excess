"""Fail when the committed .po files are not what `scripts/build_translations.py` makes from the code today.

A new or changed text that was never run through the build ships untranslated in Sinhala and Tamil without anyone
noticing. This rebuilds the catalogues, compares what they say (texts, translations, fuzzy flags) with what is in the
files now, and puts the files back as they were, so running it changes nothing. Line numbers in `#:` comments and the
creation date are ignored: they change with every edit and say nothing about the translations.

Run inside the web container or after `uv sync`:  python scripts/check_translations_current.py
Fix a failure with:                              python scripts/build_translations.py   (then commit the .po files)
"""

import subprocess
import sys
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "si", "ta")
HEADERS = ("Language", "Plural-Forms")


def catalogue_files() -> list[Path]:
    return [p for lang in LANGS for p in sorted((ROOT / "locale" / lang / "LC_MESSAGES").glob("*.po"))]


def content(path: Path) -> dict:
    """What the catalogue says, without where in the code it was found."""
    po = polib.pofile(str(path))
    entries = {
        (e.msgctxt, e.msgid, e.msgid_plural): (e.msgstr, tuple(sorted(e.msgstr_plural.items())), "fuzzy" in e.flags)
        for e in po
        if not e.obsolete
    }
    return {"headers": {k: po.metadata.get(k) for k in HEADERS}, "entries": entries}


def differences(before: dict, after: dict) -> list[str]:
    found = []
    for key in HEADERS:
        if before["headers"][key] != after["headers"][key]:
            found.append(f"header {key}: {before['headers'][key]!r} -> {after['headers'][key]!r}")
    old, new = before["entries"], after["entries"]
    found += [f"missing from the committed file: {key[1][:70]!r}" for key in new if key not in old]
    found += [f"no longer used by the code: {key[1][:70]!r}" for key in old if key not in new]
    found += [f"translation differs: {key[1][:70]!r}" for key in old if key in new and old[key] != new[key]]
    return found


def main() -> int:
    files = catalogue_files()
    saved = {path: path.read_bytes() for path in files}
    committed = {path: content(path) for path in files}
    try:
        subprocess.run([sys.executable, "scripts/build_translations.py"], cwd=ROOT, check=True, capture_output=True)
        rebuilt_files = catalogue_files()
        rebuilt = {path: content(path) for path in rebuilt_files}
    finally:
        for path, data in saved.items():
            path.write_bytes(data)
    problems = {
        path: differences(committed[path], rebuilt[path])
        for path in files
        if path in rebuilt and committed[path] != rebuilt[path]
    }
    problems.update({path: ["new catalogue file the build creates"] for path in rebuilt_files if path not in committed})
    for path, lines in problems.items():
        print(f"{path.relative_to(ROOT).as_posix()}: {len(lines)} difference(s)")
        for line in lines[:8]:
            print(f"  {line}")
    if problems:
        print("\nThe .po files are out of date. Run: python scripts/build_translations.py   and commit them.")
        return 1
    print(f"All {len(files)} .po files are current.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
