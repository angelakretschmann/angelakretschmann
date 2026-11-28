"""Inventaria e verifica a integridade de arquivos de imagem em uma pasta."""

import argparse
import csv
import hashlib
import os
import warnings
from pathlib import Path

from PIL import Image, UnidentifiedImageError

FORMATOS = {
    ".bmp": {"BMP"},
    ".gif": {"GIF"},
    ".jpeg": {"JPEG", "MPO"},
    ".jpg": {"JPEG", "MPO"},
    ".png": {"PNG"},
    ".tif": {"TIFF"},
    ".tiff": {"TIFF"},
    ".webp": {"WEBP"},
}
COLUNAS = (
    "arquivo", "status", "formato_detectado", "largura", "altura",
    "sha256", "duplicado_de", "detalhe",
)


def arquivos_da_pasta(pasta):
    def falha_de_leitura(erro):
        raise erro

    for diretorio, subpastas, nomes in os.walk(
        pasta, followlinks=False, onerror=falha_de_leitura
    ):
        subpastas.sort()
        for nome in sorted(nomes):
            caminho = Path(diretorio) / nome
            if caminho.suffix.lower() in FORMATOS and not caminho.is_symlink():
                if caminho.is_file():
                    yield caminho


def auditar(caminho, pasta, originais):
    relativo = caminho.relative_to(pasta).as_posix()
    linha = dict.fromkeys(COLUNAS, "")
    linha.update(arquivo=relativo, status="ok")
    try:
        with caminho.open("rb") as arquivo:
            resumo = hashlib.file_digest(arquivo, "sha256").hexdigest()
            linha["sha256"] = resumo
            primeiro = originais.setdefault(resumo, relativo)
            if primeiro != relativo:
                linha["duplicado_de"] = primeiro

            arquivo.seek(0)
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(arquivo) as imagem:
                    linha["formato_detectado"] = imagem.format or ""
                    linha["largura"], linha["altura"] = imagem.size
                    imagem.verify()
                arquivo.seek(0)
                with Image.open(arquivo) as imagem:
                    imagem.load()

        if linha["formato_detectado"] not in FORMATOS[caminho.suffix.lower()]:
            linha["status"] = "extensao_divergente"
            linha["detalhe"] = "A extensão não corresponde ao formato detectado."
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        linha["status"] = "imagem_acima_do_limite"
        linha["detalhe"] = "A imagem excede o limite de pixels da biblioteca."
    except UnidentifiedImageError:
        linha["status"] = "formato_nao_reconhecido"
        linha["detalhe"] = "O conteúdo não foi reconhecido como imagem."
    except OSError as erro:
        linha["status"] = (
            "erro_de_leitura" if erro.errno is not None else "imagem_ilegivel"
        )
        linha["detalhe"] = str(erro)
    except (SyntaxError, ValueError, EOFError) as erro:
        linha["status"] = "imagem_ilegivel"
        linha["detalhe"] = str(erro)
    return linha


def texto_para_planilha(valor):
    if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor


def main():
    parser = argparse.ArgumentParser(
        description="Gera um CSV de auditoria de arquivos de imagem."
    )
    parser.add_argument("pasta", type=Path, help="Pasta de imagens a inspecionar")
    parser.add_argument("--saida", type=Path, required=True, help="Novo arquivo CSV")
    args = parser.parse_args()
    if not args.pasta.is_dir():
        parser.error("a pasta de entrada precisa existir")
    if args.saida.suffix.lower() != ".csv":
        parser.error("a saída precisa ter extensão .csv")

    try:
        originais = {}
        linhas = [
            auditar(caminho, args.pasta, originais)
            for caminho in arquivos_da_pasta(args.pasta)
        ]
        with args.saida.open("x", encoding="utf-8-sig", newline="") as arquivo:
            csv_saida = csv.DictWriter(arquivo, fieldnames=COLUNAS)
            csv_saida.writeheader()
            for linha in linhas:
                csv_saida.writerow({
                    campo: texto_para_planilha(valor) for campo, valor in linha.items()
                })
    except OSError as erro:
        parser.exit(1, f"Erro na auditoria: {erro}\n")

    divergencias = sum(linha["status"] != "ok" for linha in linhas)
    duplicados = sum(bool(linha["duplicado_de"]) for linha in linhas)
    print(f"Arquivos inspecionados: {len(linhas)}")
    print(f"Arquivos com ocorrência: {divergencias}")
    print(f"Cópias idênticas identificadas: {duplicados}")
    print(f"Relatório: {args.saida}")


if __name__ == "__main__":
    main()
