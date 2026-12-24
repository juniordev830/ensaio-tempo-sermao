import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class PrivacidadeTest(unittest.TestCase):
    def cli(self, entrada, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", *args],
            input=entrada, capture_output=True, timeout=5,
        )

    def test_campos_desconhecidos_e_repetidos_nao_revelam_dados(self):
        exemplos = [
            (b'{"SEGREDO":1}', "--estrito"),
            (b'{"SEGREDO":1,"SEGREDO":2}',),
            (b'{"blocos":[{"SEGREDO":1}]}', "--estrito"),
        ]
        for entrada, *args in exemplos:
            with self.subTest(entrada=entrada):
                r = self.cli(entrada, *args)
                self.assertEqual((r.returncode, r.stdout), (2, b""))
                self.assertNotIn(b"SEGREDO", r.stderr)

    def test_caminho_inexistente_nao_aparece_no_diagnostico(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(
                [sys.executable, str(ROOT / "app.py"), str(Path(tmp) / "SEGREDO")],
                capture_output=True, timeout=5,
            )
            self.assertEqual((r.returncode, r.stdout), (2, b""))
            self.assertNotIn(b"SEGREDO", r.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO POSIX")
    def test_fifo_nao_bloqueia(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "fifo"
            os.mkfifo(caminho)
            r = subprocess.run(
                [sys.executable, str(ROOT / "app.py"), str(caminho)],
                capture_output=True, timeout=2,
            )
            self.assertEqual((r.returncode, r.stdout), (2, b""))

    def test_exportador_perl_nao_revela_json_malformado(self):
        r = subprocess.run(
            ["perl", str(ROOT / "capitulos.pl")],
            input=b'{"blocos":SEGREDO}', capture_output=True, timeout=5,
        )
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertNotIn(b"SEGREDO", r.stderr)
