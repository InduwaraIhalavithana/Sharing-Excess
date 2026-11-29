"""Create the VAPID key pair for browser push and add it to .env (setup.bat runs this). Existing keys are kept:
changing them would cut off every browser that already subscribed. The private key is never printed."""

import base64
import re

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.conf import settings
from django.core.management.base import BaseCommand


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def new_pair() -> tuple[str, str]:
    key = ec.generate_private_key(ec.SECP256R1())
    private = b64url(key.private_numbers().private_value.to_bytes(32, "big"))
    public = b64url(
        key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    )
    return public, private


class Command(BaseCommand):
    help = "Add a VAPID key pair for browser push to .env, if it has none yet."

    def handle(self, *args, **options):
        path = settings.BASE_DIR / ".env"
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        if re.search(r"^VAPID_PRIVATE_KEY=\S+", text, re.M):
            self.stdout.write("Browser push keys already set; left as they are.")
            return
        public, private = new_pair()
        text = re.sub(r"^VAPID_(PUBLIC|PRIVATE)_KEY=.*\n?", "", text, flags=re.M)
        text = text.rstrip("\n") + f"\nVAPID_PUBLIC_KEY={public}\nVAPID_PRIVATE_KEY={private}\n"
        path.write_text(text, encoding="ascii")
        self.stdout.write(self.style.SUCCESS("Browser push keys added to .env."))
