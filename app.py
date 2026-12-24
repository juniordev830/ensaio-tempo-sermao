'Estime a duração de cada bloco e descubra quanto precisa ajustar para caber no horário.'

import argparse
from contextlib import nullcontext
from io import StringIO
import sys
import os
import stat
from relatorio_csv import escrever_csv
import json
import re
from pathlib import Path
from unicodedata import normalize

PALAVRA = re.compile(r"[^\W_]+(?:[-‐‑’'][^\W_]+)*")


def texto(value, *, aceitar_vazio=False):
    if not isinstance(value, str) or (not aceitar_vazio and not value.strip()):
        raise ValueError("Use texto não vazio.")
    if re.search(r"[\ud800-\udfff]", value):
        raise ValueError("O texto contém um caractere Unicode incompleto.")
    return value.strip()


def inteiro(value, minimo=0):
    if type(value) is not int or value < minimo:
        raise ValueError(f"Use um número inteiro a partir de {minimo}.")
    return value


def segundos_de_fala(palavras, ritmo):
    return (palavras * 60 + ritmo - 1) // ritmo


def ritmo_minimo(contagens, segundos_disponiveis):
    # Cada bloco com palavras ocupa pelo menos um segundo em qualquer ritmo.
    blocos_falados = sum(1 for palavras in contagens if palavras)
    if not blocos_falados or segundos_disponiveis < blocos_falados:
        return None
    menor, maior = 1, max(contagens) * 60
    while menor < maior:
        meio = (menor + maior) // 2
        tempo = sum(segundos_de_fala(palavras, meio) for palavras in contagens)
        if tempo <= segundos_disponiveis:
            maior = meio
        else:
            menor = meio + 1
    return menor


def validar_campos(data):
    desconhecidos = data.keys() - {"palavras_por_minuto", "limite_minutos", "blocos"}
    if desconhecidos:
        raise ValueError("Campo desconhecido no roteiro.")
    blocos = data.get("blocos")
    if isinstance(blocos, list):
        for indice, bloco in enumerate(blocos, 1):
            if isinstance(bloco, dict):
                desconhecidos = bloco.keys() - {"nome", "texto", "pausa_segundos"}
                if desconhecidos:
                    raise ValueError(f"Campo desconhecido no bloco {indice}.")


def run(data, *, incluir_ritmo_minimo=False, detalhar_tempos=False, linha_do_tempo=False,
        simular_ritmo=None, simular_limite_segundos=None, mostrar_parametros=False):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data["blocos"], list) or any(not isinstance(item, dict) for item in data["blocos"]):
        raise ValueError("O campo blocos deve ser uma lista de objetos.")
    ritmo = inteiro(data["palavras_por_minuto"], 1)
    if simular_ritmo is not None:
        ritmo = inteiro(simular_ritmo, 1)
    limite = inteiro(data["limite_minutos"], 1) * 60
    if simular_limite_segundos is not None:
        limite = inteiro(simular_limite_segundos, 1)
    agenda = []
    total_pausas = 0
    total = 0
    for item in data["blocos"]:
        pausa = inteiro(item.get("pausa_segundos", 0))
        trecho = normalize("NFC", texto(item["texto"], aceitar_vazio=pausa > 0))
        palavras = len(PALAVRA.findall(trecho))
        total_pausas += pausa
        fala = segundos_de_fala(palavras, ritmo)
        bloco = {"nome": texto(item["nome"]), "palavras": palavras, "segundos": fala + pausa}
        if detalhar_tempos:
            bloco.update(fala_segundos=fala, pausa_segundos=pausa)
        fim = total + bloco["segundos"]
        if linha_do_tempo:
            bloco.update(inicio_segundos=total, fim_segundos=fim,
                         excesso_acumulado_segundos=max(0, fim - limite))
        agenda.append(bloco)
        total = fim
    relatorio = {"blocos": agenda, "duracao_total_segundos": total,
                 "folga_segundos": max(0, limite - total), "excesso_segundos": max(0, total - limite)}
    if mostrar_parametros:
        relatorio["parametros"] = {"palavras_por_minuto": ritmo, "limite_segundos": limite}
    if detalhar_tempos:
        relatorio.update(total_fala_segundos=total - total_pausas, total_pausas_segundos=total_pausas)
    if incluir_ritmo_minimo:
        relatorio["ritmo_minimo_palavras_por_minuto"] = ritmo_minimo(
            [bloco["palavras"] for bloco in agenda], limite - total_pausas,
        )
    return relatorio


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


VERSION = "0.1.0"
MAX_JSON_BYTES = 1_000_000


def abrir_arquivo_regular(caminho):
    # Evita abrir dispositivos ou bloquear numa FIFO mesmo se o caminho
    # mudar entre stat e open. Symlinks para arquivos regulares são aceitos.
    if not stat.S_ISREG(Path(caminho).stat().st_mode):
        raise ValueError("A entrada deve ser um arquivo regular ou stdin.")
    fd = os.open(caminho, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("A entrada deve ser um arquivo regular ou stdin.")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    formatos = parser.add_mutually_exclusive_group()
    formatos.add_argument("--ritmo-minimo", action="store_true", help="Calcular o ritmo mínimo para caber no limite")
    formatos.add_argument("--validar", action="store_true", help="Verificar o roteiro sem emitir relatório")
    formatos.add_argument("--csv", action="store_true", help="Exportar os tempos de cada bloco do ensaio em CSV")
    parser.add_argument("--resumo", action="store_true",
                        help="Mostrar apenas os totais no JSON, sem a lista de blocos")
    parser.add_argument("--mostrar-parametros", action="store_true",
                        help="Incluir o ritmo e o limite efetivos no JSON")
    parser.add_argument("--detalhar-tempos", action="store_true",
                        help="Separar fala e pausas por bloco e no total do JSON")
    parser.add_argument("--linha-do-tempo", action="store_true",
                        help="Mostrar início, fim e excesso acumulado por bloco no JSON")
    parser.add_argument("--falhar-se-exceder", action="store_true",
                        help="Retornar código 1 quando o ensaio exceder o limite, sem suprimir o relatório")
    parser.add_argument("--simular-ritmo", type=int, metavar="PALAVRAS_POR_MINUTO",
                        help="Experimentar outro ritmo sem alterar o arquivo ou as pausas")
    parser.add_argument("--simular-limite-segundos", type=int, metavar="SEGUNDOS",
                        help="Testar um limite em segundos sem editar o ensaio")
    parser.add_argument("--estrito", action="store_true",
                        help="Rejeitar campos desconhecidos no roteiro e em seus blocos")
    args = parser.parse_args()
    if args.validar and (
        args.resumo or args.mostrar_parametros or args.detalhar_tempos or args.linha_do_tempo
        or args.falhar_se_exceder or args.simular_ritmo is not None
        or args.simular_limite_segundos is not None
    ):
        parser.error("--validar não combina com opções de relatório, simulação ou verificação de duração.")
    if args.simular_limite_segundos is not None and args.simular_limite_segundos < 1:
        parser.error("--simular-limite-segundos exige um inteiro maior que zero.")
    if args.simular_ritmo is not None and args.simular_ritmo < 1:
        parser.error("--simular-ritmo exige um inteiro maior que zero.")
    if args.resumo and (args.csv or args.linha_do_tempo):
        parser.error("Para mostrar só os totais, não combine --resumo com --csv ou --linha-do-tempo.")
    if args.csv and args.mostrar_parametros:
        parser.error("--mostrar-parametros só está disponível em JSON; não combine com --csv.")
    if args.csv and args.detalhar_tempos:
        parser.error("--detalhar-tempos só está disponível em JSON; não combine com --csv.")
    if args.csv and args.linha_do_tempo:
        parser.error("--linha-do-tempo só está disponível em JSON; não combine com --csv.")

    try:
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_arquivo_regular(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
                object_pairs_hook=objeto_sem_campos_repetidos,
                parse_constant=rejeitar_constante_json,
            )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        if args.estrito:
            validar_campos(data)
        result = run(data, incluir_ritmo_minimo=args.ritmo_minimo,
                     detalhar_tempos=args.detalhar_tempos, linha_do_tempo=args.linha_do_tempo,
                     simular_ritmo=args.simular_ritmo,
                     simular_limite_segundos=args.simular_limite_segundos,
                     mostrar_parametros=args.mostrar_parametros)
        if args.validar:
            return 0
        # Render the whole result before exposing any output, including the CSV header.
        if args.csv:
            buffer = StringIO(newline="")
            escrever_csv(result, buffer)
            saida = buffer.getvalue()
        else:
            publico = {key: value for key, value in result.items() if key != "blocos"} if args.resumo else result
            saida = json.dumps(publico, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Não foi possível ler a entrada.\n")
    except (KeyError, TypeError, ValueError, UnicodeError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    sys.stdout.write(saida)
    return 1 if args.falhar_se_exceder and result["excesso_segundos"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

