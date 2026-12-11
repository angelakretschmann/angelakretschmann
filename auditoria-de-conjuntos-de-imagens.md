# Auditoria de conjuntos de imagens

Este projeto surgiu a partir da percepção de dificuldades práticas enfrentadas por clientes do escritório na organização e verificação de conjuntos de imagens. O protótipo em Python verifica a qualidade técnica dos arquivos de um acervo antes de sua utilização em análises, contribuindo também para a organização de evidências na perícia digital.

## O que o protótipo verifica

- Arquivos que não abrem ou cuja imagem está ilegível.
- Divergências entre a extensão do arquivo e o formato detectado.
- Cópias idênticas, agrupadas pelo hash SHA-256.

O programa percorre a pasta e suas subpastas, lê as imagens sem modificá-las e gera um CSV com o caminho relativo, o status da verificação, o formato, as dimensões, o hash e a referência à primeira cópia encontrada. Reconhece arquivos com extensão JPEG, PNG, GIF, BMP, TIFF e WebP. Nos formatos com múltiplos quadros, o carregamento dos pixels é feito no primeiro quadro. A verificação de duplicidade compara os bytes do arquivo.

## Como executar

Com Python 3.11 ou posterior, rode estes comandos a partir da raiz do repositório. Use um nome de saída que ainda não exista.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r auditoria-imagens/requirements.txt
python auditoria-imagens/auditar_imagens.py "/caminho/para/imagens" --saida relatorio.csv
```

[Código do protótipo](auditoria-imagens/auditar_imagens.py)
