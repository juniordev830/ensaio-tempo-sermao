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

    def test_sem_palavras_nao_sugere_ritmo_de_fala(self):
        entradas = [
            ([], 0, 60, 0),
            ([{"nome": "Pausa", "texto": "…", "pausa_segundos": 15}], 15, 45, 0),
            ([{"nome": "Pausa", "texto": "…", "pausa_segundos": 61}], 61, 0, 1),
        ]
        for blocos, total, folga, excesso in entradas:
            with self.subTest(total=total):
                dados = {"blocos": blocos, "limite_minutos": 1, "palavras_por_minuto": 50}
                resultado = subprocess.run(
                    [sys.executable, str(APP), "-", "--ritmo-minimo"],
                    input=json.dumps(dados).encode("utf-8"), capture_output=True, check=False,
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                relatorio = json.loads(resultado.stdout)
                self.assertEqual(relatorio["duracao_total_segundos"], total)
                self.assertEqual(relatorio["folga_segundos"], folga)
                self.assertEqual(relatorio["excesso_segundos"], excesso)
                self.assertIsNone(relatorio["ritmo_minimo_palavras_por_minuto"])

    def test_saida_padrao_sem_campo_novo(self):
        resultado = self.executar(1)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertNotIn("ritmo_minimo_palavras_por_minuto", json.loads(resultado.stdout))

    def test_flag_incompativel_com_csv(self):
        resultado = self.executar(1, "--ritmo-minimo", "--csv")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")

    def test_simula_outro_ritmo_sem_mudar_pausas_ou_limite(self):
        original = self.executar(2, "--detalhar-tempos")
        self.assertEqual(original.returncode, 0, original.stderr)
        report = json.loads(original.stdout)
        self.assertEqual(report["duracao_total_segundos"], 86)

        simulated = self.executar(2, "--simular-ritmo", "75", "--detalhar-tempos",
                                  "--ritmo-minimo", "--falhar-se-exceder")
        self.assertEqual(simulated.returncode, 0, simulated.stderr)
        report = json.loads(simulated.stdout)
        self.assertEqual(report["total_fala_segundos"], 56)
        self.assertEqual(report["total_pausas_segundos"], 2)
        self.assertEqual(report["folga_segundos"], 2)
        self.assertEqual(report["ritmo_minimo_palavras_por_minuto"], 73)

        overruns = self.executar(2, "--simular-ritmo", "60", "--csv", "--falhar-se-exceder")
        self.assertEqual(overruns.returncode, 1, overruns.stderr)
        self.assertIn(b'"37"', overruns.stdout)

    def test_simulacao_recusa_ritmo_invalido_sem_saida(self):
        for invalid in ("0", "-1", "60.5"):
            result = self.executar(0, "--simular-ritmo", invalid)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
