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

    def test_resumo_publica_so_totais_e_mantem_codigo_de_excesso(self):
        resultado = self.executar(61, "--resumo", "--falhar-se-exceder", "--detalhar-tempos")
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {
            "duracao_total_segundos": 61, "folga_segundos": 0, "excesso_segundos": 1,
            "total_fala_segundos": 0, "total_pausas_segundos": 61,
        })
        resultado = self.executar(60, "--resumo", "--falhar-se-exceder")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertNotIn("blocos", json.loads(resultado.stdout))

    def test_resumo_rejeita_formatos_incompativeis_e_valida_todos_os_blocos(self):
        for opcoes in (("--csv",), ("--linha-do-tempo",)):
            with self.subTest(opcoes=opcoes):
                resultado = self.executar(60, "--resumo", *opcoes)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("não combine", resultado.stderr)
        invalido = self.executar(-1, "--resumo")
        self.assertEqual(invalido.returncode, 2)
        self.assertEqual(invalido.stdout, "")
        self.assertIn("número inteiro", invalido.stderr)

    def test_simula_limite_em_segundos_sem_mudar_duracao(self):
        resultado = self.executar(61, "--simular-limite-segundos", "61",
                                  "--falhar-se-exceder", "--linha-do-tempo")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        report = json.loads(resultado.stdout)
        self.assertEqual(report["duracao_total_segundos"], 61)
        self.assertEqual(report["excesso_segundos"], 0)
        self.assertEqual(report["blocos"][0]["excesso_acumulado_segundos"], 0)
        exceeded = self.executar(61, "--simular-limite-segundos", "60",
                                   "--simular-ritmo", "90", "--falhar-se-exceder", "--csv")
        self.assertEqual(exceeded.returncode, 1, exceeded.stderr)
        self.assertTrue(exceeded.stdout)
        default = self.executar(61, "--falhar-se-exceder")
        self.assertEqual(default.returncode, 1)
        self.assertEqual(json.loads(default.stdout)["excesso_segundos"], 1)

    def test_limite_simulado_zero_nao_produz_relatorio(self):
        resultado = self.executar(60, "--simular-limite-segundos", "0")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")
        self.assertIn("exige um inteiro maior que zero", resultado.stderr)

    def test_resumo_pode_incluir_parametros_efetivos_sem_expor_blocos(self):
        original = self.executar(61, "--resumo")
        resultado = self.executar(61, "--resumo", "--mostrar-parametros",
                                  "--simular-ritmo", "90", "--simular-limite-segundos", "60",
                                  "--falhar-se-exceder")
        self.assertEqual(resultado.returncode, 1, resultado.stderr)
        dados = json.loads(resultado.stdout)
        self.assertEqual(dados.pop("parametros"), {
            "palavras_por_minuto": 90, "limite_segundos": 60,
        })
        self.assertEqual(dados, json.loads(original.stdout))

    def test_csv_rejeita_parametros_antes_de_ler_a_entrada(self):
        resultado = self.executar(61, "--csv", "--mostrar-parametros")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")
        self.assertIn("só está disponível em JSON", resultado.stderr)
