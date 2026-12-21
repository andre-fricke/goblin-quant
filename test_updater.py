import hashlib
import json
import plistlib
import sqlite3
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import updater as u


def metadata(version="0.3.10"):
    base = u.Release(version, "", 0).base
    return dict(tag_name="v"+version, prerelease=False, draft=False, assets=[
        dict(name=name, digest="sha256:"+"a"*64, size=47, browser_download_url=base+name)
        for name in (u.ASSET, "SHA256SUMS.txt")])


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="GQ update test ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    @patch("updater.subprocess.run")
    def test_same_certificate_required_after_transition(self,run):
        old,new = self.root/"old",self.root/"new"
        def write(bundle,pin):
            (bundle/"Contents").mkdir(parents=True,exist_ok=True)
            data = {} if pin is None else dict(GQSigningCertificate=pin)
            (bundle/"Contents/Info.plist").write_bytes(plistlib.dumps(data))
        pin = "A"*40
        write(old,None)
        write(new,pin)
        u.verify_signature(old,new)
        write(old,pin)
        u.verify_signature(old,new)
        self.assertIn(f'-R=identifier "com.goblinquant.desktop" and certificate leaf = H"{pin}"',
                      run.call_args.args[0])
        run.side_effect = subprocess.CalledProcessError(1,"codesign")
        with self.assertRaisesRegex(ValueError,"invalid app signature"):
            u.verify_signature(old,new)
        for value in (None,"B"*40):
            write(new,value)
            with self.assertRaisesRegex(ValueError,"changed"):
                u.verify_signature(old,new)
        self.assertEqual(run.call_count,3)
        write(old,None)
        write(new,'A" or always')
        with self.assertRaisesRegex(ValueError,"Invalid signing"):
            u.verify_signature(old,new)

    def test_numeric_version_order_and_filter(self):
        with patch.object(u, "read_url", return_value=json.dumps(metadata()).encode()):
            self.assertEqual(u.check("0.3.9").version, "0.3.10")
            self.assertIsNone(u.check("0.3.10"))
            self.assertIsNone(u.check("1.0.0"))
        for flag in ("prerelease", "draft"):
            self.assertIsNone(u.parse_release(dict(metadata(), **{flag: True}), "0.3.2"))
        for tag in ("v2.1.0-beta", "v2/../../../", "v1.0"):
            with self.assertRaises(ValueError):
                u.parse_release(dict(metadata(), tag_name=tag), "0.3.2")

    def test_pinned_source(self):
        for url in ("http://github.com/x", "https://github.com.other.org/", "file:///tmp/gq"):
            self.assertFalse(u.trusted(url))
        self.assertTrue(u.trusted("https://release-assets.githubusercontent.com/download"))
        data = metadata()
        data["assets"][0]["browser_download_url"] = "https://github.com/some/other/repo"
        with self.assertRaises(ValueError):
            u.parse_release(data, "0.3.2")

    def test_download_digest_and_length(self):
        payload = b"example"
        release = u.Release("0.3.3", hashlib.sha256(payload).hexdigest(), len(payload))
        manifest = (release.digest + "  " + u.ASSET).encode()
        target = self.root/"update.zip"
        for responses in ([manifest, b"tamper!"], [manifest, b"short"], [b"invalid"]):
            with patch.object(u, "read_url", side_effect=responses), self.assertRaises(ValueError):
                u.download(release, target)
            self.assertFalse(target.exists())
        with patch.object(u, "read_url", side_effect=[manifest, payload]):
            u.download(release, target)
        self.assertEqual(target.read_bytes(), payload)

    def test_archive_identity_and_paths(self):
        archive = self.root/"update.zip"
        info = dict(CFBundleIdentifier="com.goblinquant.desktop",
                    CFBundleShortVersionString="0.3.4", CFBundleExecutable="GoblinQuant")
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(u.APP+"/Contents/Info.plist", plistlib.dumps(info))
        u.validate_archive(archive, "0.3.4")
        with self.assertRaises(ValueError):
            u.validate_archive(archive, "0.4.0")
        with zipfile.ZipFile(archive, "a") as z:
            z.writestr(u.APP+"/../outside", "bad")
        with self.assertRaises(ValueError):
            u.validate_archive(archive, "0.3.4")

    def test_escaping_symlink(self):
        archive = self.root/"bad.zip"
        link = zipfile.ZipInfo(u.APP+"/Contents/foo")
        link.external_attr = 0o120777 << 16
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr(link, "../../outside")
        with self.assertRaises(ValueError):
            u.validate_archive(archive, "0.4.0")

    def test_backup_copies_existing_portfolios(self):
        db = self.root/"market.sqlite3"
        with closing(sqlite3.connect(db)) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("CREATE TABLE portfolio AS SELECT 100 AS balance")
            conn.commit()
            u.backup(db)
        with closing(sqlite3.connect(self.root/"before-update.sqlite3")) as copy:
            self.assertEqual(copy.execute("SELECT balance FROM portfolio").fetchone()[0], 100)

    def test_install_path_and_marker(self):
        self.assertEqual(u.install_location("/Applications/GoblinQuant.app/Contents/MacOS/GoblinQuant"),
                         Path("/Applications/GoblinQuant.app"))
        with self.assertRaises(ValueError):
            u.install_location("/tmp/GoblinQuant.app/Contents/MacOS/GoblinQuant")
        u.ready(["app", "--update-ready", "a"*32], self.root)
        self.assertTrue((self.root/("ready-"+"a"*32)).exists())

    def run_helper(self, fail):
        stage = self.root/".gq-update-example"
        stage.mkdir()
        (self.root/u.APP).write_text("old")
        (stage/u.APP).write_text("new")
        swap = stage/"swap"
        swap.write_text('#!/bin/bash\nset -e\nmv "$1" "$1.tmp"\nmv "$2" "$1"\nmv "$1.tmp" "$2"\n')
        swap.chmod(0o700)
        starter = self.root/"launch"
        action = 'exit 1' if fail else 'touch "$PWD/ready-${!#}"'
        starter.write_text('#!/bin/bash\nif [[ "$2" == "-W" ]]; then '+action+'; fi\n')
        starter.chmod(0o700)
        script = Path("relaunch.sh").read_text().replace("/usr/bin/open", '"$PWD/launch"')
        result = subprocess.run(["bash","-c",script,"test","99999999",self.root/u.APP,
                                 stage,self.root,"a"*32], cwd=self.root, timeout=10)
        self.assertEqual(result.returncode, int(fail))
        self.assertEqual((self.root/u.APP).read_text(), "old" if fail else "new")
        self.assertEqual((self.root/"update-failed").exists(), fail)
        self.assertFalse(stage.exists())

    def test_relaunch(self):
        self.run_helper(False)

    def test_restore(self):
        self.run_helper(True)
