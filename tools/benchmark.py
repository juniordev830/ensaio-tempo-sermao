"""Mede cálculo em memória com dados fictícios, sem gravação nem rede."""
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import run


if __name__ == "__main__":
    print(platform.platform(), platform.python_version())
    for size in (10, 100, 1000, 5000):
        data = dict(limite_minutos=90, palavras_por_minuto=120,
                    blocos=[dict(nome=f"Bloco {i}", texto="palavra fictícia " * 5,
                                 pausa_segundos=2) for i in range(size)])
        raw = json.dumps(data, ensure_ascii=False).encode()
        assert len(raw) <= 1_000_000
        times = []
        for _ in range(10):
            start = perf_counter()
            result = run(data, incluir_ritmo_minimo=True, linha_do_tempo=True)
            times.append((perf_counter() - start) * 1000)
            assert result["duracao_total_segundos"] == size * 7
        print(f"{size} blocos / {len(raw)} bytes: mediana {median(times):.2f} ms")
