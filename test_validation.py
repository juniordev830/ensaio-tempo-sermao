import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app import run

ROOT = Path(__file__).resolve().parent

class InputValidationTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))

    def test_root_must_be_object(self):
        for value in (None, [], "texto", 3, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(value)

    def test_valid_input_is_not_mutated(self):
        original = copy.deepcopy(self.data)
        run(self.data)
        self.assertEqual(self.data, original)

    def test_invalid_json_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text('{"incompleto":', encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_cli_rejects_unpaired_unicode_surrogate(self):
        self.data["blocos"][0]["nome"] = "\ud800"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "app.py"), str(path)],
                capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("Unicode", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(Path(tmp) / "missing.json")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_collection_requires_objects(self):
        for value in ({}, None, "", 42, [None], ["texto"], [[]], [True]):
            with self.subTest(value=value):
                data = copy.deepcopy(self.data)
                data['blocos'] = value
                with self.assertRaises(ValueError):
                    run(data)

    def test_invalid_collection_cli(self):
        self.data['blocos'] = {}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    @unittest.skipUnless(hasattr(sys, "set_int_max_str_digits"), "Python sem limite de conversão decimal")
    def test_output_conversion_error_has_no_partial_report(self):
        # Each pause fits the decimal input limit, but their sum needs an extra digit.
        pausa = "9" * 640
        entrada = ('{"palavras_por_minuto": 60, "limite_minutos": 1, "blocos": ['
                   '{"nome":"Primeira pausa","texto":"","pausa_segundos":' + pausa + '},'
                   '{"nome":"Segunda pausa","texto":"","pausa_segundos":' + pausa + '}]}')
        for opcoes in ([], ["--linha-do-tempo"], ["--detalhar-tempos"]):
            with self.subTest(opcoes=opcoes):
                result = subprocess.run(
                    [sys.executable, "-X", "int_max_str_digits=640", str(ROOT / "app.py"), "-", *opcoes],
                    input=entrada.encode("utf-8"), capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)

        # Adding the single second of speech produces an unserializable CSV row.
        csv = subprocess.run(
            [sys.executable, "-X", "int_max_str_digits=640", str(ROOT / "app.py"), "-", "--csv"],
            input=entrada.replace('"texto":""', '"texto":"palavra"').encode("utf-8"),
            capture_output=True, check=False,
        )
        self.assertEqual(csv.returncode, 2)
        self.assertEqual(csv.stdout, b"")
        self.assertNotIn(b"Traceback", csv.stderr)

    def test_strict_cli_rejects_misspelled_fields_and_keeps_default_compatible(self):
        cmd = [sys.executable, str(ROOT / "app.py"), "-", "--resumo"]

        def cli(data, *flags):
            return subprocess.run([*cmd, *flags], input=json.dumps(data),
                                  text=True, capture_output=True, check=False)

        valid = cli(self.data, "--estrito")
        self.assertEqual(valid.returncode, 0, valid.stderr)
        for key, nested, context in (
            ("limite_minuto", False, "roteiro"),
            ("pausa_segundo", True, "bloco 2"),
        ):
            with self.subTest(key=key):
                data = copy.deepcopy(self.data)
                target = data["blocos"][1] if nested else data
                target[key] = 30
                compatible = cli(data)
                self.assertEqual(compatible.returncode, 0, compatible.stderr)
                self.assertEqual(compatible.stdout, valid.stdout)
                strict = cli(data, "--estrito")
                self.assertEqual(strict.returncode, 2)
                self.assertEqual(strict.stdout, "")
                self.assertIn(context, strict.stderr)
                self.assertNotIn(key, strict.stderr)
