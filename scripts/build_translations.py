"""Build the Sinhala and Tamil catalogues: extract the site's strings, add the allauth strings the site shows,
fill in translations from locale/site_si_ta.py, locale/domain_si_ta.py and locale/allauth_si_ta.py, and compile.

Run inside the web container:  python scripts/build_translations.py
"""

import os
import subprocess
import sys
from pathlib import Path

import polib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "locale"))
import account_si_ta  # noqa: E402
import allauth_si_ta  # noqa: E402
import django_si_ta  # noqa: E402
import domain_si_ta  # noqa: E402
import en_overrides  # noqa: E402
import help_si_ta  # noqa: E402
import jobs_si_ta  # noqa: E402
import privacy_si_ta  # noqa: E402
import public_si_ta  # noqa: E402
import quality_si_ta  # noqa: E402
import refresh_si_ta  # noqa: E402
import site_si_ta  # noqa: E402

LANGS = {"si": 0, "ta": 1}
SKIP_ALLAUTH = (
    "socialaccount",
    "usersessions",
    "mfa",
    "headless",
    "webauthn",
    "phone",
    "passkey",
    "idp",
    "oidc",
    "saml",
)


def allauth_entries() -> list[polib.POEntry]:
    import allauth

    po = polib.pofile(str(Path(allauth.__file__).parent / "locale" / "en" / "LC_MESSAGES" / "django.po"))
    keep = []
    for e in po:
        files = [f for f, _line in e.occurrences if not any(s in f for s in SKIP_ALLAUTH)]
        if e.occurrences and files:
            keep.append(e)
    return keep


def django_entries() -> list[polib.POEntry]:
    """Only the Django core and auth messages we translate (form errors, password rules)."""
    import django

    base = Path(django.__file__).parent
    wanted = set(django_si_ta.TR) | set(django_si_ta.PLURALS)
    found = []
    for rel in ("conf/locale/en/LC_MESSAGES/django.po", "contrib/auth/locale/en/LC_MESSAGES/django.po"):
        found += [e for e in polib.pofile(str(base / rel)) if e.msgid in wanted and not e.msgctxt]
    return found


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    ignores = ["spikes/*", "docs/*", "staticfiles/*", "locale/*", "tests/*", "scripts/*"]
    cmd = [sys.executable, "manage.py", "makemessages", "--no-obsolete", "-l", "si", "-l", "ta", "-l", "en"]
    for pattern in ignores:
        cmd += ["--ignore", pattern]
    subprocess.run(cmd, cwd=ROOT, check=True)

    extra = allauth_entries() + django_entries()
    for lang, idx in LANGS.items():
        path = ROOT / "locale" / lang / "LC_MESSAGES" / "django.po"
        po = polib.pofile(str(path), wrapwidth=0)
        po.metadata["Plural-Forms"] = "nplurals=2; plural=(n != 1);"
        po.metadata["Language"] = lang
        known = {(e.msgctxt, e.msgid) for e in po}
        for e in extra:
            if (e.msgctxt, e.msgid) not in known:
                po.append(
                    polib.POEntry(
                        msgctxt=e.msgctxt,
                        msgid=e.msgid,
                        msgid_plural=e.msgid_plural,
                        msgstr="",
                        msgstr_plural={0: "", 1: ""} if e.msgid_plural else {},
                        occurrences=[("allauth", "")],
                        flags=list(e.flags),
                    )
                )
        missing = []
        for e in po:
            # Only our dictionaries count. makemessages "fuzzy" guesses from similar strings (e.g. "Delete my account"
            # guessed as "Create an account") must never ship, even after the fuzzy flag is gone.
            e.msgstr = ""
            e.msgstr_plural = {k: "" for k in e.msgstr_plural}
            if e.msgid_plural:
                pair = (
                    site_si_ta.PLURALS.get(e.msgid)
                    or public_si_ta.PLURALS.get(e.msgid)
                    or account_si_ta.PLURALS.get(e.msgid)
                    or quality_si_ta.PLURALS.get(e.msgid)
                    or refresh_si_ta.PLURALS.get(e.msgid)
                    or allauth_si_ta.PLURALS.get(e.msgid)
                    or django_si_ta.PLURALS.get(e.msgid)
                )
                if pair:
                    e.msgstr_plural = {0: pair[idx][0], 1: pair[idx][1]}
            elif e.msgctxt:
                pair = allauth_si_ta.CONTEXT.get((e.msgctxt, e.msgid))
                if pair:
                    e.msgstr = pair[idx]
            else:
                pair = (
                    site_si_ta.TR.get(e.msgid)
                    or domain_si_ta.TR.get(e.msgid)
                    or public_si_ta.TR.get(e.msgid)
                    or account_si_ta.TR.get(e.msgid)
                    or jobs_si_ta.TR.get(e.msgid)
                    or privacy_si_ta.TR.get(e.msgid)
                    or quality_si_ta.TR.get(e.msgid)
                    or refresh_si_ta.TR.get(e.msgid)
                    or help_si_ta.TR.get(e.msgid)
                    or allauth_si_ta.TR.get(e.msgid)
                    or django_si_ta.TR.get(e.msgid)
                )
                if pair:
                    e.msgstr = pair[idx]
            if "fuzzy" in e.flags:
                e.flags.remove("fuzzy")
            done = all(e.msgstr_plural.values()) if e.msgid_plural else bool(e.msgstr)
            if not done and "allauth" not in [o[0] for o in e.occurrences]:
                missing.append(e.msgid)
        po.save(str(path))
        translated = len([e for e in po if e.translated()])
        print(f"{lang}: {len(po)} entries, {translated} translated; site strings missing: {len(missing)}")
        for m in missing:
            print("   missing:", m[:90])
    write_english_overrides(extra)
    subprocess.run([sys.executable, "manage.py", "compilemessages", "-v0"], cwd=ROOT, check=True)


def write_english_overrides(extra: list[polib.POEntry]) -> None:
    """English catalogue: only sentence-case replacements for allauth's Title Case strings."""
    path = ROOT / "locale" / "en" / "LC_MESSAGES" / "django.po"
    po = polib.pofile(str(path), wrapwidth=0)
    po.metadata["Language"] = "en"
    po.metadata["Plural-Forms"] = "nplurals=2; plural=(n != 1);"
    known = {(e.msgctxt, e.msgid) for e in po}
    for e in extra:
        if e.msgid in en_overrides.TR and (e.msgctxt, e.msgid) not in known:
            po.append(polib.POEntry(msgctxt=e.msgctxt, msgid=e.msgid, msgstr="", occurrences=[("allauth", "")]))
    for e in po:
        if not e.msgid_plural:
            e.msgstr = en_overrides.TR.get(e.msgid, "")
        if "fuzzy" in e.flags:
            e.flags.remove("fuzzy")
    po.save(str(path))
    print(f"en: {len([e for e in po if e.msgstr])} sentence-case overrides")


if __name__ == "__main__":
    main()
