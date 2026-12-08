import json
import subprocess
import sys
import unittest
from pathlib import Path

APP = Path(__file__).with_name("app.py")


class PausaSemTextoTest(unittest.TestCase):
    def executar(self, blocos):
        dados = {"blocos": blocos, "limite_minutos": 1, "palavras_por_minuto": 60}
        return subprocess.run(
            [sys.executable, str(APP), "-", "--ritmo-minimo"],
            input=json.dumps(dados).encode(), capture_output=True, check=False,
        )

    def test_pausa_reserva_tempo_sem_contar_palavras(self):
        for texto in ("", " \t\n"):
            with self.subTest(texto=texto):
                resultado = self.executar([
                    {"nome": "Pausa", "texto": texto, "pausa_segundos": 59},
                    {"nome": "Parte", "texto": "frase breve"},
                ])
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                relatorio = json.loads(resultado.stdout)
                self.assertEqual(relatorio["blocos"][0], {
                    "nome": "Pausa", "palavras": 0, "segundos": 59,
                })
                self.assertEqual(relatorio["duracao_total_segundos"], 61)
                self.assertEqual(relatorio["excesso_segundos"], 1)
                self.assertEqual(relatorio["ritmo_minimo_palavras_por_minuto"], 120)

    def test_bloco_incompleto_continua_invalido(self):
        for bloco in (
            {"nome": "Pausa", "texto": ""},
            {"nome": "Pausa", "texto": " ", "pausa_segundos": 0},
            {"nome": "Pausa", "texto": None, "pausa_segundos": 10},
            {"nome": "Pausa", "pausa_segundos": 10},
            {"nome": "", "texto": "", "pausa_segundos": 10},
        ):
            with self.subTest(bloco=bloco):
                resultado = self.executar([bloco])
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
