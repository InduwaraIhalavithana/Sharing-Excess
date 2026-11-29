"""Make review sheets for a native speaker: every Sinhala and Tamil string next to its English text and the page it
appears on, with empty columns for a verdict and a better wording. Opens in Excel (UTF-8 with BOM).

    python scripts/translation_review.py translation-review/

Corrections go back into locale/*_si_ta.py (the dictionaries are the only source; see scripts/build_translations.py).
"""

import csv
import sys
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"si": "Sinhala", "ta": "Tamil"}


def where(entry: polib.POEntry) -> str:
    files = sorted({f.replace("templates/", "").replace("apps/", "") for f, _line in entry.occurrences})
    return ", ".join(files[:3]) + (" …" if len(files) > 3 else "")


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for lang, name in NAMES.items():
        po = polib.pofile(str(ROOT / "locale" / lang / "LC_MESSAGES" / "django.po"))
        rows = []
        for e in po:
            if not e.translated():
                continue
            if e.msgid_plural:
                rows.append([e.msgid, e.msgstr_plural.get(0, ""), where(e)])
                rows.append([e.msgid_plural, e.msgstr_plural.get(1, ""), where(e)])
            else:
                rows.append([e.msgid, e.msgstr, where(e)])
        rows.sort(key=lambda r: (r[2] == "allauth", r[2], r[0].lower()))
        path = out / f"review-{lang}.csv"
        with path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["English", name, "Where it appears", "OK? (yes / no)", "Better wording", "Notes"])
            for english, translated, place in rows:
                writer.writerow([english, translated, place, "", "", ""])
        print(f"{path}: {len(rows)} strings")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "translation-review")
