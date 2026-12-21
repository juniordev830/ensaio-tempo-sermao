import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")


class ValidarRoteiroTest(unittest.TestCase):
    def executar(self, dados, *opcoes):
        return subprocess.run(
            [sys.executable, str(APP), "-", "--validar", *opcoes],
            input=json.dumps(dados), text=True, capture_output=True, timeout=10,
        )

    def setUp(self):
        self.roteiro = {"palavras_por_minuto": 1, "limite_minutos": 1,
                        "blocos": [{"nome": "Rascunho privado", "texto": "palavra palavra"}]}

    def test_entrada_valida_e_silenciosa_mesmo_quando_excede_tempo(self):
        r = self.executar(self.roteiro, "--estrito")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_entrada_invalida_nao_gera_relatorio(self):
        self.roteiro["blocos"][0]["pausa_segundos"] = -1
        r = self.executar(self.roteiro)
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("número inteiro", r.stderr)
        self.assertNotIn("Rascunho privado", r.stderr)

    def test_rejeita_parametros_de_saida_e_simulacao(self):
        for opcoes in [("--resumo",), ("--csv",), ("--simular-ritmo", "120"),
                       ("--falhar-se-exceder",)]:
            with self.subTest(opcoes=opcoes):
                r = self.executar(self.roteiro, *opcoes)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertIn("--validar", r.stderr)
