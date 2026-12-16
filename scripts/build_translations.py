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
import admin_si_ta  # noqa: E402
import allauth_si_ta  # noqa: E402
import django_si_ta  # noqa: E402
import domain_si_ta  # noqa: E402
import en_overrides  # noqa: E402
import help_si_ta  # noqa: E402
import jobs_si_ta  # noqa: E402
import privacy7b_si_ta  # noqa: E402
import privacy_si_ta  # noqa: E402
import public_si_ta  # noqa: E402
import quality_si_ta  # noqa: E402
import refresh_si_ta  # noqa: E402
import robust_si_ta  # noqa: E402
import safety7e_si_ta  # noqa: E402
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


def admin_entries() -> list[polib.POEntry]:
    """Django admin and auth messages, and the Unfold theme's (it ships no catalogue of its own)."""
    import django

    base = Path(django.__file__).parent / "contrib"
    wanted = set(admin_si_ta.TR) | set(admin_si_ta.PLURALS)
    found: dict[str, polib.POEntry] = {}
    for rel in ("admin/locale/en/LC_MESSAGES/django.po", "auth/locale/en/LC_MESSAGES/django.po"):
        found.update({e.msgid: e for e in polib.pofile(str(base / rel)) if e.msgid in wanted and not e.msgctxt})
    for msgid in wanted - set(found):
        if msgid in admin_si_ta.PLURALS:
            plural = {"entry": "entries"}.get(msgid, msgid.replace("result", "results").replace("entry", "entries"))
            found[msgid] = polib.POEntry(msgid=msgid, msgid_plural=plural)
        else:
            found[msgid] = polib.POEntry(msgid=msgid)
    return [found[msgid] for msgid in sorted(found)]


def build_javascript(lang: str, idx: int) -> None:
    """The admin's own scripts (calendar, "n selected") read a separate "djangojs" catalogue."""
    import django

    source = Path(django.__file__).parent / "contrib" / "admin" / "locale" / "en" / "LC_MESSAGES" / "djangojs.po"
    po = polib.POFile(wrapwidth=0)
    po.metadata = {
        "Content-Type": "text/plain; charset=UTF-8",
        "Plural-Forms": "nplurals=2; plural=(n != 1);",
        "Language": lang,
    }
    missing = []
    for e in polib.pofile(str(source)):
        entry = polib.POEntry(msgctxt=e.msgctxt, msgid=e.msgid, msgid_plural=e.msgid_plural)
        if e.msgid_plural and e.msgid in admin_si_ta.JS_PLURALS:
            one, many = admin_si_ta.JS_PLURALS[e.msgid][idx]
            entry.msgstr_plural = {0: one, 1: many}
        elif e.msgctxt and (e.msgctxt, e.msgid) in admin_si_ta.JS_CONTEXT:
            entry.msgstr = admin_si_ta.JS_CONTEXT[(e.msgctxt, e.msgid)][idx]
        elif not e.msgctxt and e.msgid in admin_si_ta.JS:
            entry.msgstr = admin_si_ta.JS[e.msgid][idx]
        else:
            missing.append(e.msgid)
            continue
        po.append(entry)
    po.save(str(ROOT / "locale" / lang / "LC_MESSAGES" / "djangojs.po"))
    print(f"{lang} javascript: {len(po)} translated; missing: {missing}")


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    ignores = ["spikes/*", "docs/*", "staticfiles/*", "locale/*", "tests/*", "scripts/*"]
    cmd = [sys.executable, "manage.py", "makemessages", "--no-obsolete", "-l", "si", "-l", "ta", "-l", "en"]
    for pattern in ignores:
        cmd += ["--ignore", pattern]
    subprocess.run(cmd, cwd=ROOT, check=True)

    extra = allauth_entries() + django_entries() + admin_entries()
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
                known.add((e.msgctxt, e.msgid))  # two sources can list the same message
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
                    or admin_si_ta.PLURALS.get(e.msgid)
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
                    or privacy7b_si_ta.TR.get(e.msgid)
                    or quality_si_ta.TR.get(e.msgid)
                    or refresh_si_ta.TR.get(e.msgid)
                    or safety7e_si_ta.TR.get(e.msgid)
                    or robust_si_ta.TR.get(e.msgid)
                    or help_si_ta.TR.get(e.msgid)
                    or allauth_si_ta.TR.get(e.msgid)
                    or django_si_ta.TR.get(e.msgid)
                    or admin_si_ta.TR.get(e.msgid)  # last: the site's own wording wins
                )
                if pair:
                    e.msgstr = pair[idx]
            if "fuzzy" in e.flags:
                e.flags.remove("fuzzy")
            done = all(e.msgstr_plural.values()) if e.msgid_plural else bool(e.msgstr)
            if not done and "allauth" not in [o[0] for o in e.occurrences]:
                missing.append(e.msgid)
        po.save(str(path))
        build_javascript(lang, idx)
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
