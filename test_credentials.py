import plistlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import credentials
from exchange import Blocked, REPO


class CredentialsTest(unittest.TestCase):
    def test_existing_account_and_service(self):
        source = Path(__file__).with_name("keychain.m").read_text()
        self.assertIn(f'"{REPO}"', source)
        self.assertIn('"com.goblinquant.desktop.sync"', source)

    @patch("credentials.subprocess.run")
    def test_signed_helper_and_private_pipe(self, run):
        secret = "github_pat_fixture"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve() / "MacOS"
            folder.mkdir()
            binary = folder / "GoblinQuantKeychain"
            binary.touch()
            (folder.parent / "Info.plist").write_bytes(
                plistlib.dumps({"GQSigningCertificate": "A"*40}))
            with patch("sys.executable", str(folder / "GoblinQuant")), patch("sys.frozen", True, create=True):
                run.return_value = subprocess.CompletedProcess([], 0, b"")
                credentials.token(secret)
                verify, save = run.call_args_list
                self.assertIn("A"*40, str(verify.args))
                self.assertTrue(verify.kwargs["check"])
                self.assertEqual(save.args[0], [binary, "set"])
                self.assertEqual(save.kwargs["input"], secret.encode())
                self.assertNotIn(secret, str(save.kwargs["env"]))
                run.return_value = subprocess.CompletedProcess([], 0, secret.encode())
                self.assertEqual(credentials.token(), secret)
                self.assertEqual(run.call_args.args[0], [binary, "get"])
                credentials.token("")
                self.assertEqual(run.call_args.args[0], [binary, "delete"])
                run.reset_mock()
                run.side_effect = subprocess.CalledProcessError(1, "codesign")
                with self.assertRaises(Blocked):
                    credentials.token(secret)
                self.assertEqual(run.call_count, 1)
                binary.unlink()
                with self.assertRaises(Blocked):
                    credentials.token()
                self.assertEqual(run.call_count, 1)

    @patch("credentials.helper", return_value="/test")
    @patch("credentials.subprocess.run")
    def test_fail_closed(self, run, helper):
        for rc, data in [(77, b"github_pat_fixture"), (0, b"oops"), (0, b"github_pat_x\n")]:
            run.return_value = subprocess.CompletedProcess([], rc, data)
            with self.assertRaises(Blocked):
                credentials.token()
        run.side_effect = subprocess.TimeoutExpired("helper", 120)
        with self.assertRaises(Blocked):
            credentials.token()
