import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")


class FalharSeExcederTest(unittest.TestCase):
    def executar(self, pausa, *opcoes):
        dados = {
            "limite_minutos": 1,
            "palavras_por_minuto": 120,
            "blocos": [{"nome": "Pausa", "texto": "", "pausa_segundos": pausa}],
        }
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps(dados), encoding="utf-8", capture_output=True, timeout=5,
        )

    def test_informa_excesso_com_relatorio_completo_em_json_ou_csv(self):
        for formato in (("--linha-do-tempo", "--ritmo-minimo"), ("--csv",)):
            with self.subTest(formato=formato):
                original = self.executar(61, *formato)
                resultado = self.executar(61, *formato, "--falhar-se-exceder")
                self.assertEqual(original.returncode, 0)
                self.assertEqual(resultado.returncode, 1, resultado.stderr)
                self.assertTrue(original.stdout)
                self.assertEqual(resultado.stdout, original.stdout)
                self.assertEqual(resultado.stderr, "")

    def test_cabe_no_limite_inclusivo_e_distingue_erro_de_entrada(self):
        for pausa in (59, 60):
            with self.subTest(pausa=pausa):
                resultado = self.executar(pausa, "--falhar-se-exceder")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(json.loads(resultado.stdout)["excesso_segundos"], 0)
        invalido = self.executar(-1, "--csv", "--falhar-se-exceder")
        self.assertEqual(invalido.returncode, 2)
        self.assertEqual(invalido.stdout, "")
        self.assertIn("número inteiro", invalido.stderr)
