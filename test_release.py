import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


class ReleaseTest(unittest.TestCase):
    def test_pacote_reproduzivel_e_fluxo_extraido(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            packages = [folder / f"{n}.zip" for n in range(2)]
            for path in packages:
                subprocess.run([sys.executable, ROOT / "tools/release.py", path],
                               check=True, timeout=15)
            self.assertEqual(packages[0].read_bytes(), packages[1].read_bytes())
            extracted = folder / "extraido"
            with ZipFile(packages[0]) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("LICENSE", archive.namelist())
                self.assertFalse(any(n.startswith(".git") for n in archive.namelist()))
                archive.extractall(extracted)
            source = extracted / "exemplo.json"
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            # Use the actual script entry point from the extracted release.
            def cli(*args):
                return subprocess.run([sys.executable, "app.py", "exemplo.json", *args],
                                      cwd=extracted, capture_output=True, check=True, timeout=10).stdout
            report = cli()
            self.assertEqual(json.loads(report)["duracao_total_segundos"], 34)
            self.assertEqual(json.loads(cli("--resumo"))["folga_segundos"], 26)
            self.assertNotIn(b"Introdu", cli("--resumo"))
            self.assertIn(b";", cli("--csv"))
            chapters = subprocess.run(["perl", "capitulos.pl"], cwd=extracted,
                                      input=report, capture_output=True, check=True, timeout=10).stdout
            self.assertIn(b"00:00:34.000", chapters)
            self.assertEqual(cli("--validar"), b"")
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)
