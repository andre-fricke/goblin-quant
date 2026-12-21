"""Exercise the actual packaged app, installer and swap in a temporary directory."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import updater


def check():
    version = Path("VERSION").read_text().strip()
    package = Path(sys.argv[1]) if len(sys.argv)>1 else Path("dist/GoblinQuant-arm64.zip")
    with tempfile.TemporaryDirectory(prefix="GQ update ") as root:
        folder = Path(root).resolve()
        original = folder/updater.APP
        original.mkdir()
        (original/"sentinel").touch()
        with patch.object(updater, "download", lambda _, dst: shutil.copyfile(package, dst)):
            stage = updater.prepare(updater.Release(version, "", 0), original)
        # Run the new app in smoke mode so no personal account or database is used.
        script = Path("relaunch.sh").read_text().replace(
            '/usr/bin/open -n -W "$app" --args --update-ready "$token"',
            '"$app/Contents/MacOS/GoblinQuant" --smoke-test "$marker"')
        subprocess.run(["bash", "-c", script, "test", "99999999", original, stage,
                        folder, "b"*32], check=True, timeout=110,
                       env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
        if stage.exists() or not (original/"Contents/MacOS/GoblinQuant").is_file():
            raise RuntimeError("Installer did not finish")
        subprocess.run(["codesign", "--verify", "--deep", "--strict", original], check=True)
        print("Verified archive, preflight, atomic swap, packaged restart and acknowledgement")


if __name__ == "__main__":
    check()
