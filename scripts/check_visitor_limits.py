"""Proves that two visitors behind nginx do not share a rate limit, on a running "prodlike" stack.

Starts two containers (two addresses) on the stack's network. The first uses up the contact-form and failed sign-in
limits; the second must still get through, and the first must stay blocked when it forges the address headers.

    docker compose --profile prodlike up -d --build app ws proxy
    python3 scripts/check_visitor_limits.py

It saves contact messages and resets and fills the rate limits, so it runs only in CI or on a throwaway stack
(COMPOSE_PROJECT_NAME other than the normal one). The database must be migrated.
"""

import http.cookiejar
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SITE = "https://proxy"
FORGED = {"X-Forwarded-For": "203.0.113.7", "X-Real-IP": "203.0.113.7"}


# ---------- runs inside a visitor container ----------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def visit(form: str, times: int, forge: bool) -> list[str]:
    context = ssl.create_default_context(cadata=os.environ["PROXY_CERT"])  # the stack's self-signed certificate
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=context),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        _NoRedirect(),
    )
    url = SITE + {"contact": "/en/contact/", "login": "/en/accounts/login/"}[form]
    headers = {"Origin": SITE, "Referer": url, **(FORGED if forge else {})}

    def send(data=None) -> tuple[int, str]:
        body = urllib.parse.urlencode(data).encode() if data else None
        try:
            with opener.open(urllib.request.Request(url, body, headers), timeout=20) as response:  # noqa: S310  https only
                return response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()

    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', send()[1]).group(1)
    outcomes = []
    for number in range(times):
        data = {"csrfmiddlewaretoken": token}
        if form == "contact":
            data |= {"name": "Limit check", "email": "limit@check.example.test", "message": "Checking the rate limit."}
            status, page = send(data)
            outcome = "allowed" if status == 302 else "blocked" if "Too many attempts" in page else str(status)
        else:
            # A new address each time, so only the per-visitor limit counts, not the per-account one.
            data |= {
                "login": f"nobody{number}-{os.urandom(4).hex()}@check.example.test",
                "password": "not-the-one",  # allow-secret: made up, the sign-in must fail
            }
            status, page = send(data)
            if status == 429 or "Too many failed login attempts" in page:
                outcome = "blocked"
            else:
                outcome = "allowed" if status == 200 and "are not correct" in page else str(status)
        outcomes.append(outcome)
    return outcomes


# ---------- runs on the host ----------


def docker(*args: str, stdin: str | None = None) -> str:
    done = subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True, encoding="utf-8")  # noqa: S607
    if done.returncode:
        sys.exit(f"docker {' '.join(args)} failed:\n{done.stderr}")
    return done.stdout.strip()


def main() -> int:
    if not os.environ.get("CI") and os.environ.get("COMPOSE_PROJECT_NAME", "sharing-excess-v3") == "sharing-excess-v3":
        sys.exit("Refusing to run: set COMPOSE_PROJECT_NAME to a throwaway stack (this writes messages and limits).")
    proxy = docker("compose", "--profile", "prodlike", "ps", "-q", "proxy")
    app = docker("compose", "--profile", "prodlike", "ps", "-q", "app")
    if not proxy or not app:
        sys.exit("Start the stack first: docker compose --profile prodlike up -d --build app ws proxy")
    network = docker("inspect", proxy, "-f", "{{range $name, $v := .NetworkSettings.Networks}}{{$name}}{{end}}")
    image = docker("inspect", app, "-f", "{{.Config.Image}}")
    certificate = docker("exec", proxy, "cat", "/etc/nginx/certs/fullchain.pem")
    source = Path(__file__).read_text(encoding="utf-8")

    # Containers get reused addresses, so counts left by an earlier run or the browser tests could be theirs.
    clear = "redis-cli --scan --pattern '*rl:*' | xargs -r redis-cli del"
    docker("compose", "exec", "-T", "redis", "sh", "-c", clear)

    visitors: list[str] = []
    try:
        for _ in range(2):  # both stay up, so they cannot be given the same address
            options = ["-d", "--rm", "--network", network, "-e", f"PROXY_CERT={certificate}"]
            visitors.append(docker("run", *options, image, "sleep", "600"))
        first, second = visitors
        addresses = [docker("exec", v, "hostname", "-i") for v in visitors]
        print(f"Visitor A is {addresses[0]}, visitor B is {addresses[1]}")
        if addresses[0] == addresses[1]:
            sys.exit("Both visitors got the same address")

        def run(visitor: str, form: str, times: int, forge: bool = False) -> list[str]:
            args = ["exec", "-i", visitor, "python", "-", "visit", form, str(times), str(int(forge))]
            return json.loads(docker(*args, stdin=source))

        failed = 0

        def expect(label: str, got: list[str], wanted: list[str]) -> None:
            nonlocal failed
            ok = got == wanted
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {label}: {got if not ok else wanted[-1]}")

        for form, limit in (("contact", 5), ("login", 10)):
            until_blocked = ["allowed"] * limit + ["blocked"]
            expect(f"{form}: A is stopped after {limit}", run(first, form, limit + 1), until_blocked)
            expect(f"{form}: B still gets through", run(second, form, 1), ["allowed"])
            expect(f"{form}: A cannot forge its address", run(first, form, 1, forge=True), ["blocked"])
        return 1 if failed else 0
    finally:
        for visitor in visitors:
            docker("rm", "-f", visitor)


if __name__ == "__main__":
    if sys.argv[1:2] == ["visit"]:
        print(json.dumps(visit(sys.argv[2], int(sys.argv[3]), sys.argv[4] == "1")))
    else:
        sys.exit(main())
