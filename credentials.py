"""Private sync credentials. Only the authenticated, bundled helper opens Keychain."""
from pathlib import Path
import plistlib
import re
import subprocess
import sys

from exchange import Blocked


def helper():
    folder = Path(sys.executable).resolve().parent
    binary = folder / "GoblinQuantKeychain"
    if not getattr(sys, "frozen", False) or binary.is_symlink() or not binary.is_file():
        raise Blocked("Keychain helper missing · install the signed release")
    info = plistlib.loads((folder.parent / "Info.plist").read_bytes())
    pin = info.get("GQSigningCertificate", "")
    if not isinstance(pin, str) or not re.fullmatch("[a-fA-F0-9]{40}", pin):
        raise Blocked("Missing Keychain signing identity")
    rule = f'identifier "com.goblinquant.keychain.v1" and certificate leaf = H"{pin}"'
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "--all-architectures",
                    "-R=" + rule, binary], check=True, timeout=15,
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return binary


def _call(op, payload=b""):
    try:
        # Keep inputs and results off the command line, log and environment.
        result = subprocess.run([helper(), op], input=payload, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"},
                                timeout=120, check=False)
        if result.returncode == 0:
            return result.stdout
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException):
        pass
    raise Blocked("Keychain unavailable · check GitHub Sync")


def token(value=None):
    if value is None:
        raw = _call("get")
        if not (raw.startswith(b"github_pat_") and 11 < len(raw) <= 1024
                and all(33 <= c <= 126 for c in raw)):
            raise Blocked("Invalid Keychain entry · check GitHub Sync")
        return raw.decode("ascii")
    if value:
        if not (value.startswith("github_pat_") and 11 < len(value) <= 1024
                and value.isascii() and value.isprintable() and " " not in value):
            raise Blocked("Invalid GitHub token")
        _call("set", value.encode("ascii"))
    else:
        _call("delete")
