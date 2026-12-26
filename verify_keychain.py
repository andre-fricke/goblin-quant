"""CI only. The fixture binary is compiled against a throwaway keychain."""
import hashlib
from pathlib import Path
import subprocess
import sys

app = Path(sys.argv[1]).resolve()
binary = app / "Contents/MacOS/GoblinQuant"
helper = binary.with_name("GoblinQuantKeychain")
state = Path(sys.argv[3])
sample = b"github_pat_ci_fixture_only"


def run(argv, data=b"", status=0, expected=b""):
    proc = subprocess.run(argv, input=data, stdout=subprocess.PIPE, timeout=20)
    if proc.returncode != status or proc.stdout != expected:
        raise RuntimeError(f"Unexpected result for {argv[-1]}, status {proc.returncode}")


def call(op, *args, **kwargs):
    run([binary, helper, op], *args, **kwargs)


def cdhash(path):
    report = subprocess.check_output(["codesign", "--display", "--verbose=4", path], stderr=subprocess.STDOUT)
    for line in report.splitlines():
        key, _, value = line.strip().partition(b"=")
        if key.lower() == b"cdhash" and len(value) >= 40:
            return value
    raise RuntimeError("Missing CDHash in verbose codesign output")


fingerprint = hashlib.sha256(helper.read_bytes()).hexdigest().encode()
if sys.argv[2] == "before":
    run([helper, "get"], status=77)
    call("set", sample)
    call("get", expected=sample)
    state.write_bytes(cdhash(binary) + b"\n" + fingerprint)
elif sys.argv[2] == "foreign":
    run([binary, helper, "get"], status=77)
else:
    old, first = state.read_bytes().splitlines()
    if old == cdhash(binary) or first != fingerprint:
        raise RuntimeError("Need distinct app revisions and identical helper bytes")
    call("get", expected=sample)
    call("set", sample + b"2")
    call("get", expected=sample + b"2")
    call("delete")
    call("get", status=1)
    print("Keychain test passed: two app CDHashes, one unchanged helper, no UI, foreign caller denied.")
