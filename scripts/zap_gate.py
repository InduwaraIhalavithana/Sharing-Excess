"""Read a ZAP baseline report (-J zap.json) and fail the build on anything that matters.

Fails on: any High alert, and any Medium alert except the accepted ones below.
Accepted (see docs/security.md): the Django admin (Unfold) needs inline and eval scripts, so its pages get a looser
Content-Security-Policy. Only signed-in staff can see those pages.
Low and informational alerts are printed but do not fail the build.
"""

import json
import sys

ACCEPTED_MEDIUM = {"10055": "/admin/"}  # plugin id -> path that every instance must be under


def main(path: str) -> int:
    with open(path, encoding="utf-8") as fh:
        report = json.load(fh)
    failures = []
    for site in report.get("site", []):
        for alert in site.get("alerts", []):
            risk, plugin, name = int(alert["riskcode"]), str(alert["pluginid"]), alert["name"]
            uris = [i["uri"] for i in alert.get("instances", [])]
            if risk >= 2:
                allowed = ACCEPTED_MEDIUM.get(plugin)
                if risk == 2 and allowed and all(allowed in u for u in uris):
                    print(f"accepted  medium {plugin} {name}")
                    continue
                failures.append(f"{['', '', 'MEDIUM', 'HIGH'][risk]} {plugin} {name}: {', '.join(uris[:3])}")
            else:
                print(f"note      {['info', 'low'][risk]:6} {plugin} {name}")
    for line in failures:
        print("FAIL     ", line)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "zap.json"))
