"""Registra e confere o conteúdo de arquivos por caminho relativo e SHA-256."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

VERSAO = 1
HASH_SHA256 = re.compile(r"[a-f0-9]{64}")


def agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def falha_de_leitura(erro):
    raise erro


def assinatura_metadados(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def registrar_arquivo(caminho, antes):
    opcoes = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    opcoes |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(caminho, opcoes), "rb") as arquivo:
        inicial = os.fstat(arquivo.fileno())
        if not stat.S_ISREG(inicial.st_mode) or (
            assinatura_metadados(inicial) != assinatura_metadados(antes)
        ):
            raise ValueError(f"Arquivo mudou antes da leitura: {caminho}")
        resumo = hashlib.file_digest(arquivo, "sha256").hexdigest()
        final = os.fstat(arquivo.fileno())

    if assinatura_metadados(final) != assinatura_metadados(caminho.lstat()) or (
        assinatura_metadados(inicial) != assinatura_metadados(final)
    ):
        raise ValueError(f"Arquivo mudou durante a leitura: {caminho}")
    return {"tamanho_bytes": final.st_size, "sha256": resumo}


def examinar(pasta):
    arquivos = {}
    for diretorio, subpastas, nomes in os.walk(
        pasta, followlinks=False, onerror=falha_de_leitura
    ):
        subpastas.sort()
        for nome in sorted(nomes):
            caminho = Path(diretorio) / nome
            info = caminho.lstat()
            if stat.S_ISREG(info.st_mode):
                relativo = caminho.relative_to(pasta).as_posix()
                arquivos[relativo] = registrar_arquivo(caminho, info)
    return arquivos


def gravar_json(caminho, dados):
    texto = json.dumps(dados, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    with caminho.open("x", encoding="utf-8") as arquivo:
        arquivo.write(texto)


def ler_inventario(caminho):
    conteudo = caminho.read_bytes()
    dados = json.loads(conteudo)
    if (
        not isinstance(dados, dict)
        or dados.get("tipo") != "inventario"
        or dados.get("versao") != VERSAO
        or dados.get("algoritmo") != "SHA-256"
        or not isinstance(dados.get("origem_informada"), str)
        or not isinstance(dados.get("registrado_em"), str)
        or not isinstance(dados.get("arquivos"), dict)
    ):
        raise ValueError("O arquivo não é um inventário SHA-256 compatível.")
    for nome, item in dados["arquivos"].items():
        relativo = PurePosixPath(nome)
        if (
            relativo.is_absolute()
            or not relativo.parts
            or ".." in relativo.parts
            or relativo.as_posix() != nome
            or not isinstance(item, dict)
            or type(item.get("tamanho_bytes")) is not int
            or item["tamanho_bytes"] < 0
            or not isinstance(item.get("sha256"), str)
            or not HASH_SHA256.fullmatch(item["sha256"])
        ):
            raise ValueError(f"Registro inválido no inventário: {nome!r}")
    return dados, hashlib.sha256(conteudo).hexdigest()


def comparar(referencia, atual):
    resultado = {"identicos": [], "alterados": [], "acrescentados": [], "ausentes": []}
    for nome in sorted(referencia.keys() | atual.keys()):
        anterior = referencia.get(nome)
        agora_registro = atual.get(nome)
        if anterior is None:
            resultado["acrescentados"].append({"arquivo": nome, **agora_registro})
        elif agora_registro is None:
            resultado["ausentes"].append({"arquivo": nome, **anterior})
        elif anterior == agora_registro:
            resultado["identicos"].append(nome)
        else:
            resultado["alterados"].append(
                {"arquivo": nome, "anterior": anterior, "atual": agora_registro}
            )
    return resultado


def main():
    parser = argparse.ArgumentParser(
        description="Gera um inventário ou confere arquivos por SHA-256."
    )
    modos = parser.add_subparsers(dest="modo", required=True)
    registrar = modos.add_parser("registrar", help="Registra os arquivos recebidos")
    registrar.add_argument("--origem", required=True, help="Origem informada pelo usuário")
    conferir = modos.add_parser("conferir", help="Compara a pasta a um inventário")
    conferir.add_argument("--inventario", type=Path, required=True)
    for modo in (registrar, conferir):
        modo.add_argument("pasta", type=Path)
        modo.add_argument("--saida", type=Path, required=True, help="Novo arquivo JSON")
    args = parser.parse_args()
    pasta = args.pasta.resolve()
    if not pasta.is_dir():
        parser.error("a pasta de entrada precisa existir")
    if args.saida.resolve().is_relative_to(pasta):
        parser.error("escolha uma saída fora da pasta inspecionada")
    if args.modo == "registrar" and not args.origem.strip():
        parser.error("informe a origem dos arquivos")

    try:
        if args.modo == "registrar":
            arquivos = examinar(pasta)
            gravar_json(args.saida, {
                "tipo": "inventario",
                "versao": VERSAO,
                "algoritmo": "SHA-256",
                "registrado_em": agora(),
                "origem_informada": args.origem.strip(),
                "arquivos": arquivos,
            })
            print(f"Inventário salvo em {args.saida} ({len(arquivos)} arquivos).")
            return 0

        if args.inventario.resolve().is_relative_to(pasta):
            parser.error("guarde o inventário inicial fora da pasta inspecionada")
        inventario, resumo_inventario = ler_inventario(args.inventario)
        resultado = comparar(inventario["arquivos"], examinar(pasta))
        totais = {grupo: len(itens) for grupo, itens in resultado.items()}
        gravar_json(args.saida, {
            "tipo": "conferencia",
            "versao": VERSAO,
            "algoritmo": "SHA-256",
            "conferido_em": agora(),
            "referencia": {
                "arquivo": args.inventario.name,
                "sha256": resumo_inventario,
                "registrado_em": inventario["registrado_em"],
                "origem_informada": inventario["origem_informada"],
            },
            "totais": totais,
            "resultado": resultado,
        })
        print(" | ".join(f"{grupo}: {total}" for grupo, total in totais.items()))
        print(f"Relatório salvo em {args.saida}.")
        return 2 if any(totais[g] for g in ("alterados", "acrescentados", "ausentes")) else 0
    except (OSError, ValueError) as erro:
        parser.exit(1, f"Erro: {erro}\n")


if __name__ == "__main__":
    raise SystemExit(main())
