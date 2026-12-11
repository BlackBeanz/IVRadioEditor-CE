import tempfile
import unittest
from pathlib import Path
from ce_registry import discover
from ce_diagnostics import inventory

class CompleteEditionTests(unittest.TestCase):
    def test_campaign_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for prefix, config in [("", "sounds.dat15"), ("TLAD", "ep1_radio_sounds.dat15"), ("TBoGT", "EP2_RADIO_SOUNDS.DAT15"), ("update", "sounds.dat15")]:
                audio = root / prefix / "pc/audio"
                (audio / "config").mkdir(parents=True)
                (audio / "config" / config).write_bytes(b"BEAT")
                (audio / "sfx").mkdir()
                (audio / "sfx/radio_beat_95.rpf").write_bytes(b"test")
            rows = discover(root)
            self.assertEqual(len(rows), 4)
            self.assertEqual({r["campaign"] for r in rows}, {"Niko", "Johnny", "Luis"})
            self.assertEqual(sum(r["override"] for r in rows), 1)
            self.assertTrue(all(r["metadata"] for r in rows))

    def test_inventory_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "GTAIV.exe").touch()
            path = root / "pc/audio/config/sounds.dat15"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"\x00RADIO_BEAT_95_MUSIC\x00")
            before = path.read_bytes()
            report = inventory(root)
            self.assertEqual(report["files"][0]["readable_station_strings"], ["RADIO_BEAT_95_MUSIC"])
            self.assertEqual(path.read_bytes(), before)

if __name__ == "__main__":
    unittest.main()
