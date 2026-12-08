import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")


class DetalharTemposTest(unittest.TestCase):
    def cli(self, dados, *opcoes):
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps(dados).encode("utf-8"), capture_output=True, timeout=5,
        )

    def test_separa_fala_arredondada_e_pausas_em_cada_bloco(self):
        dados = dict(palavras_por_minuto=120, limite_minutos=1, blocos=[
            dict(nome="Início", texto="um dois três", pausa_segundos=4),
            dict(nome="Intervalo", texto="", pausa_segundos=58),
            dict(nome="Fim", texto="quatro"),
        ])
        normal = self.cli(dados, "--ritmo-minimo")
        self.assertEqual(normal.returncode, 0, normal.stderr)
        detalhado = self.cli(dados, "--ritmo-minimo", "--detalhar-tempos")
        self.assertEqual(detalhado.returncode, 0, detalhado.stderr)
        resultado = json.loads(detalhado.stdout)
        self.assertEqual(resultado.pop("total_fala_segundos"), 3)
        self.assertEqual(resultado.pop("total_pausas_segundos"), 62)
        self.assertEqual(resultado["duracao_total_segundos"], 65)
        self.assertEqual(resultado["excesso_segundos"], 5)
        self.assertIsNone(resultado["ritmo_minimo_palavras_por_minuto"])
        self.assertEqual(
            [(b.pop("fala_segundos"), b.pop("pausa_segundos")) for b in resultado["blocos"]],
            [(2, 4), (0, 58), (1, 0)],
        )
        self.assertEqual(resultado, json.loads(normal.stdout))

    def test_ensaio_vazio_tem_totais_zero(self):
        dados = dict(palavras_por_minuto=120, limite_minutos=1, blocos=[])
        detalhado = self.cli(dados, "--detalhar-tempos")
        self.assertEqual(detalhado.returncode, 0, detalhado.stderr)
        resultado = json.loads(detalhado.stdout)
        self.assertEqual(resultado["total_fala_segundos"], 0)
        self.assertEqual(resultado["total_pausas_segundos"], 0)
        self.assertEqual(resultado["blocos"], [])

    def test_rejeita_detalhamento_com_csv(self):
        dados = dict(palavras_por_minuto=120, limite_minutos=1, blocos=[])
        resultado = self.cli(dados, "--csv", "--detalhar-tempos")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"--detalhar-tempos", resultado.stderr)
        self.assertIn(b"--csv", resultado.stderr)
