"""Cria uma distribuição de código-fonte, com caminhos e metadados fixos."""
import argparse
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import VERSION

FILES = (
    "LICENSE", "README.md", "app.py", "relatorio_csv.py", "capitulos.pl",
    "exemplo.json", "docs/ENGENHARIA_REVERSA.md", "docs/RELEASE.md",
    "docs/specs/detalhar-tempos.md", "docs/specs/pausa-sem-texto.md",
    "tools/release.py", "tools/benchmark.py", "test_app.py", "test_capitulos.py",
    "test_detalhar_tempos.py", "test_falhar_se_exceder.py",
    "test_json_size_limit.py", "test_linha_do_tempo.py", "test_pausa_sem_texto.py",
    "test_privacidade.py", "test_release.py", "test_ritmo_minimo.py",
    "test_saida_csv.py", "test_stdin.py", "test_validar_roteiro.py", "test_validation.py",
)


def package(output):
    # Modo exclusivo: nunca substitui um pacote anterior.
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(FILES):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / name).read_bytes(),
                             compress_type=ZIP_DEFLATED, compresslevel=9)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default=f"ensaio-tempo-sermao-{VERSION}.zip")
    package(parser.parse_args().output)
