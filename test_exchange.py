import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import exchange as x
import goblinquant as g
from test_trading import snapshot,T

SCAN = "AH1:eu-2-113:1700000000:1700000010:0:10000:20:10:5:20:5:1,6889:1700000009:750:730:1000:1:730:220:1:6"
META = dict(id=x.REPO_ID,full_name=x.REPO,visibility="private",private=True)


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base/"_forever_"
        (self.root/"Interface/AddOns").mkdir(parents=True)
        self.path = self.root/"WTF/Account/Personal/SavedVariables/GoblinQuant.lua"
        self.path.parent.mkdir(parents=True)
        self.path.write_text('GoblinQuantAuto = "Personal"\nGoblinQuantScans = {\n"'+SCAN+'", -- [1]\n[2] = "'+SCAN+'",\n}\n')
        self.db = base/"test.sqlite"
        db = g.open_db(self.db)
        g.ingest(db,snapshot(count=3),T)
        db.close()

    def test_roundtrip(self):
        worker = x.Exchange()
        with patch("exchange.upload") as put:
            for _ in range(2):
                result = worker.run(self.db,self.root,lambda:"local-secret")
                self.assertEqual(result, ("Watchlist ready · 1 scans","Synced · 2 reports"))
            self.assertEqual(put.call_count,2)
            for call in put.call_args_list:
                self.assertNotIn(b"Personal",call.args[2])
                self.assertNotIn(b"local-secret",call.args[2])
        self.assertIn('GQ3:eu-2-113:',(x.folder(self.root)/"References.lua").read_text())

    def test_probe_upgrade_preserves_watchlist_and_standalone(self):
        target = x.folder(self.root)
        target.mkdir()
        (target/"GoblinQuant.toc").write_text("## Title: GoblinQuant\n## Version: 0.5.11\n")
        watch = b"-- GoblinQuant watchlist\n-- keep this list\n"
        (target/"References.lua").write_bytes(watch)
        old = target.parent/"GoblinQuantProbe"
        old.mkdir()
        (old/"Probe.lua").write_text("standalone")
        character = self.path.parent.parent/"Realm"/"Character"/"SavedVariables"/"GoblinQuant.lua"
        character.parent.mkdir(parents=True)
        character.write_text('GoblinQuantLedger = {["123"]={net=-11}}')
        saved = self.path.read_bytes()
        for _ in range(2):
            x.install(target)
            toc = (target/"GoblinQuant.toc").read_text()
            self.assertIn("## Version: "+g.VERSION, toc)
            self.assertIn("## SavedVariablesPerCharacter: GoblinQuantDiagnostics, GoblinQuantTestLot, GoblinQuantLedger",toc)
            for name in ("ProbeMail.lua","ProbeLot.lua","Ledger.lua","Positions.lua","Probe.lua"):
                self.assertIn(name,toc.splitlines())
                self.assertTrue((target/name).read_bytes())
            self.assertEqual((target/"References.lua").read_bytes(), watch)
            self.assertEqual((old/"Probe.lua").read_text(), "standalone")
            self.assertEqual(self.path.read_bytes(), saved)
            self.assertEqual(character.read_text(), 'GoblinQuantLedger = {["123"]={net=-11}}')

    def test_partial(self):
        for bad in ("", "evil()", SCAN.replace("eu-","us-"), SCAN.replace("0010:","5500:"),
                    SCAN[:-1],SCAN.replace(":220:",":221:")):
            with self.assertRaises(ValueError):
                x.parse_scan(bad)
        self.path.write_text('GoblinQuantScans = {\n"'+SCAN+'",')
        with self.assertRaises(ValueError):
            x.scans(self.root)

    def test_links(self):
        x.folder(self.root).symlink_to(self.root)
        with self.assertRaises(x.Blocked):
            x.folder(self.root)
        self.path.unlink()
        self.path.symlink_to(self.db)
        with self.assertRaises(x.Blocked):
            x.scans(self.root)

    def test_private_only(self):
        for bad in (dict(META,private=False),dict(META,id=1),{},dict(META,visibility="public")):
            with patch("exchange.api",side_effect=[None,bad]) as api, self.assertRaises(x.Blocked):
                x.upload("test",x.SIM,b"report")
            self.assertEqual(api.call_count,2)

    def test_create_update_and_duplicate(self):
        old = dict(sha="old",type="file",encoding="base64",content=base64.b64encode(b"old").decode())
        for previous in (None,old):
            with patch("exchange.api",side_effect=[previous,META,{}]) as api:
                x.upload("test",x.AH,b"new")
                self.assertEqual("sha" in api.call_args.args[2], bool(previous))
        with patch("exchange.api",return_value=old) as api:
            x.upload("test",x.AH,b"old")
            self.assertEqual(api.call_count,1)
