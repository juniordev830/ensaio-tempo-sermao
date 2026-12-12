import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")


class LinhaDoTempoTest(unittest.TestCase):
    def test_cronometro_acumulado_inclui_pausa_e_indica_onde_estoura(self):
        dados = dict(palavras_por_minuto=120, limite_minutos=1, blocos=[
            dict(nome="Abertura", texto="um dois três", pausa_segundos=4),
            dict(nome="Pausa", texto="", pausa_segundos=54),
            dict(nome="Sem duração", texto="…"),
            dict(nome="Conclusão", texto="quatro", pausa_segundos=3),
        ])
        entrada = json.dumps(dados).encode("utf-8")

        def cli(*opcoes):
            return subprocess.run(
                [sys.executable, str(APP), "-", *opcoes], input=entrada,
                capture_output=True, timeout=5,
            )

        padrao = cli("--detalhar-tempos", "--ritmo-minimo")
        com_linha = cli("--linha-do-tempo", "--detalhar-tempos", "--ritmo-minimo")
        self.assertEqual(com_linha.returncode, 0, com_linha.stderr)
        resultado = json.loads(com_linha.stdout)
        self.assertEqual(
            [(b.pop("inicio_segundos"), b.pop("fim_segundos"),
              b.pop("excesso_acumulado_segundos")) for b in resultado["blocos"]],
            [(0, 6, 0), (6, 60, 0), (60, 60, 0), (60, 64, 4)],
        )
        self.assertEqual(resultado, json.loads(padrao.stdout))

        incompativel = cli("--linha-do-tempo", "--csv")
        self.assertEqual(incompativel.returncode, 2)
        self.assertEqual(incompativel.stdout, b"")
        self.assertIn(b"--linha-do-tempo", incompativel.stderr)
