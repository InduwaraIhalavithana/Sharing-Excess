"""Fails if the production image holds secrets or real data: .env files, database dumps, uploads, data exports,
.git or a .venv. Every layer is read, so a file added and removed again later is still found.

    python3 scripts/check_image_contents.py --plant   # CI only: fake files .dockerignore must keep out
    docker build --target prod -t sharing-excess:ci .
    python3 scripts/check_image_contents.py sharing-excess:ci

Only file names are read and printed, never contents.
"""

import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
DECOYS = [
    ".env",
    ".env.local",
    "config/.env",
    "backups/decoy.dump",
    "docs/decoy.dump",
    "media/decoy.jpg",
    "private/decoy.zip",
    ".venv/decoy",
]  # .git is already there in a checkout


def plant() -> None:
    if not os.environ.get("CI"):
        sys.exit("Refusing to plant: this writes fake secrets and dumps into the folder, so it runs only with CI set.")
    for name in DECOYS:
        path = ROOT / name
        if not path.exists():  # never overwrite a real one
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("decoy for the image check\n", encoding="utf-8")


def forbidden(path: PurePosixPath) -> bool:
    """For a path relative to /app."""
    name = path.name
    return (
        (name.startswith(".env") and name != ".env.example")
        or name.endswith(".dump")
        or path.parts[0] in {"backups", "media", "private"}
        or bool({".git", ".venv"} & set(path.parts))
    )


def app_files(image: str) -> set[PurePosixPath]:
    """Every file any layer of the image puts under /app."""
    found: set[PurePosixPath] = set()
    with tempfile.TemporaryDirectory() as folder:
        saved = Path(folder) / "image.tar"
        subprocess.run(["docker", "save", "-o", str(saved), image], check=True)  # noqa: S607
        with tarfile.open(saved) as outer:
            for layer in json.load(outer.extractfile("manifest.json"))[0]["Layers"]:
                with tarfile.open(fileobj=outer.extractfile(layer), mode="r:*") as inner:
                    for member in inner:
                        parts = PurePosixPath(member.name).parts
                        deleted_marker = parts and parts[-1].startswith(".wh.")
                        if parts[:1] == ("app",) and not member.isdir() and not deleted_marker:
                            found.add(PurePosixPath(*parts[1:]))
    return found


def main(image: str) -> int:
    files = app_files(image)
    if PurePosixPath("manage.py") not in files:
        sys.exit(f"/app/manage.py is not in {image}: the image was not read properly")
    bad = sorted(str(f) for f in files if forbidden(f))
    if bad:
        print(f"FAIL {image} holds {len(bad)} files that must not be in it:")
        print("\n".join(f"  /app/{f}" for f in bad[:20]))
        return 1
    print(f"ok   {len(files)} files under /app, no .env, dumps, uploads, .git or .venv")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--plant":
        plant()
    else:
        sys.exit(main(sys.argv[1]))
