import json
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).with_name("app.py")


class RitmoMinimoTest(unittest.TestCase):
    def executar(self, pausa, *opcoes, palavras=35):
        blocos = [
            {"nome": "Leitura", "texto": " ".join(["texto"] * palavras),
             "pausa_segundos": pausa},
            {"nome": "Aplicação", "texto": " ".join(["texto"] * palavras)},
        ]
        dados = {"blocos": blocos, "limite_minutos": 1, "palavras_por_minuto": 50}
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps(dados).encode("utf-8"), capture_output=True, check=False,
        )

    def test_ritmo_minimo_respeita_arredondamento_por_bloco(self):
        resultado = self.executar(1, "--ritmo-minimo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout)["ritmo_minimo_palavras_por_minuto"], 73)

    def test_ritmo_inviavel_quando_pausas_consumem_o_horario(self):
        resultado = self.executar(60, "--ritmo-minimo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIsNone(json.loads(resultado.stdout)["ritmo_minimo_palavras_por_minuto"])

    def test_saida_padrao_sem_campo_novo(self):
        resultado = self.executar(1)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertNotIn("ritmo_minimo_palavras_por_minuto", json.loads(resultado.stdout))

    def test_flag_incompativel_com_csv(self):
        resultado = self.executar(1, "--ritmo-minimo", "--csv")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
