import json
import shutil
import subprocess
import unittest
from pathlib import Path

from app import run


ROOT = Path(__file__).parent


@unittest.skipUnless(shutil.which("perl"), "O exportador usa Perl")
class CapitulosTest(unittest.TestCase):
    def exportar(self, report, *args):
        return subprocess.run(
            ["perl", ROOT / "capitulos.pl", *args],
            input=json.dumps(report, ensure_ascii=False).encode("utf-8"),
            capture_output=True, timeout=10,
        )

    def test_relatorio_real(self):
        report = run(json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8")))
        result = self.exportar(report)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("00:00:00.000 --> 00:00:15.000\nIntrodução", result.stdout.decode())
        self.assertIn("00:00:15.000 --> 00:00:34.000\nConclusão", result.stdout.decode())

    def test_bloco_vazio_e_caracteres_reservados(self):
        result = self.exportar({"blocos": [
            {"nome": "Sem duração", "segundos": 0},
            {"nome": "A\n& <B> --> C", "segundos": 3661},
        ]})
        self.assertEqual(result.stdout.decode(), "WEBVTT\n\n00:00:00.000 --> 01:01:01.000\nA &amp; &lt;B&gt; --&gt; C\n")

    def test_rejeita_duracao_negativa_sem_saida_parcial(self):
        result = self.exportar({"blocos": [{"nome": "A", "segundos": -1}]})
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")

    def test_desloca_marcas_sem_alterar_duracoes_ou_texto(self):
        result = self.exportar({"blocos": [
            {"nome": "Abertura", "segundos": 0},
            {"nome": "Introdução & oração", "segundos": 2},
            {"nome": "Conclusão", "segundos": 3},
        ]}, "--inicio-segundos", "3599")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "WEBVTT\n\n00:59:59.000 --> 01:00:01.000\nIntrodução &amp; oração\n"
            "\n01:00:01.000 --> 01:00:04.000\nConclusão\n",
        )

    def test_aceita_limites_do_deslocamento(self):
        report = {"blocos": [{"nome": "A", "segundos": 1}]}
        zero = self.exportar(report, "--inicio-segundos", "0")
        limite = self.exportar(report, "--inicio-segundos", "86400")
        self.assertEqual(zero.returncode, 0, zero.stderr)
        self.assertEqual(limite.returncode, 0, limite.stderr)
        self.assertEqual(zero.stdout, self.exportar(report).stdout)
        self.assertIn(b"24:00:00.000 --> 24:00:01.000", limite.stdout)

    def test_rejeita_argumentos_invalidos_sem_saida_parcial(self):
        report = {"blocos": [{"nome": "A", "segundos": 1}]}
        for args in [
            ("--inicio-segundos",), ("--inicio-segundos", "-1"),
            ("--inicio-segundos", "1.5"), ("--inicio-segundos", "86401"),
            ("--inicio-segundos", "９"), ("--inicio-segundos", "9" * 100),
            ("--inicio-segundos", "30", "extra"), ("--outra-opcao", "1"),
        ]:
            with self.subTest(args=args):
                result = self.exportar(report, *args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"--inicio-segundos", result.stderr)

    def test_limita_entrada_stdin_sem_cortar_json_valido(self):
        limit = 1_000_000
        document = b'{"blocos":[{"nome":"A","segundos":1}]}'
        valid = document + b" " * (limit - len(document))
        accepted = subprocess.run(
            ["perl", ROOT / "capitulos.pl"], input=valid,
            capture_output=True, timeout=10,
        )
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertIn(b"00:00:00.000 --> 00:00:01.000", accepted.stdout)

        oversized = subprocess.run(
            ["perl", ROOT / "capitulos.pl"], input=valid + b" ",
            capture_output=True, timeout=10,
        )
        self.assertEqual(oversized.returncode, 2)
        self.assertEqual(oversized.stdout, b"")
        self.assertIn(b"limite", oversized.stderr.lower())

    def test_rejeita_tempo_acumulado_fora_do_limite_sem_saida_parcial(self):
        casos = [
            ({"blocos": [{"nome": "A", "segundos": 1}, {"nome": "B", "segundos": 2147483647}]}, ()),
            ({"blocos": [{"nome": "A", "segundos": 2147483647}]}, ("--inicio-segundos", "1")),
            ({"blocos": [{"nome": "A", "segundos": "9" * 100}]}, ()),
        ]
        for report, args in casos:
            with self.subTest(args=args, report=report):
                result = self.exportar(report, *args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")

    def test_aceita_limite_exato_do_tempo_acumulado(self):
        result = self.exportar({"blocos": [{"nome": "A", "segundos": 2147483647}]})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"596523:14:07.000", result.stdout)

    def test_rejeita_controles_proibidos_sem_saida_parcial(self):
        for titulo in ("A\x00B", "A\x1bB", "A\x7fB", "A\x85B"):
            with self.subTest(titulo=titulo):
                r = self.exportar({"blocos": [
                    {"nome": "válido", "segundos": 1},
                    {"nome": titulo, "segundos": 1},
                ]})
                self.assertEqual((r.returncode, r.stdout), (2, b""))

    def test_rejeita_unicode_invalido_sem_relatorio_parcial(self):
        for data in (b'{"blocos":[{"nome":"A\\ud800","segundos":1}]}',
                     b'{"blocos":[{"nome":"A\xff","segundos":1}]}'):
            r = subprocess.run(["perl", ROOT / "capitulos.pl"], input=data,
                               capture_output=True, timeout=10)
            self.assertEqual((r.returncode, r.stdout), (2, b""))
