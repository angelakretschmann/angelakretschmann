# Inventário e verificador de integridade de arquivos periciais

Ferramenta local em Python para registrar arquivos recebidos em uma perícia e conferir depois o conteúdo de uma pasta de trabalho. Funciona com fotos, PDFs, vídeos e outros arquivos regulares. Lê os arquivos por subpasta, preserva seus bytes e grava os relatórios fora da pasta inspecionada. Links simbólicos e arquivos especiais ficam fora do inventário.

## Registrar e conferir

Requer Python 3.11 ou posterior e usa apenas a biblioteca padrão. A partir da raiz do repositório, execute:

```bash
python3 integridade-arquivos-periciais/inventario.py registrar "/caminho/recebidos" \
  --origem "Documentos e fotos recebidos da parte" --saida inventario.json

python3 integridade-arquivos-periciais/inventario.py conferir "/caminho/pasta-de-trabalho" \
  --inventario inventario.json --saida conferencia.json
```

O **inventário** registra a origem informada, a data de registro em UTC e o caminho relativo, o tamanho e o SHA-256 de cada arquivo. A **conferência** identifica arquivos idênticos, alterados, acrescentados e ausentes. Para os alterados, apresenta o tamanho e o hash antes e depois. O relatório inclui o SHA-256 do próprio inventário usado como referência. Use um novo nome para cada saída.

A comparação usa o caminho relativo. Um arquivo renomeado aparece como ausente no caminho anterior e acrescentado no novo. O resultado descreve a correspondência com o inventário escolhido a partir da data de registro. Guarde o inventário inicial separadamente dos arquivos examinados e registre a procedência e as transferências no controle do caso.

## Demonstração com arquivos fictícios

Execute a partir da raiz do repositório. O exemplo cria duas pastas temporárias e deixa os relatórios nesse mesmo diretório.

```bash
demo=$(mktemp -d)
mkdir "$demo/recebidos" "$demo/trabalho"
printf 'Descrição fictícia\n' > "$demo/recebidos/descricao.txt"
printf 'Nota fictícia\n' > "$demo/recebidos/nota.txt"
printf 'Anexo fictício\n' > "$demo/recebidos/anexo.txt"
cp "$demo/recebidos/"*.txt "$demo/trabalho/"

python3 integridade-arquivos-periciais/inventario.py registrar "$demo/recebidos" \
  --origem "Demonstração com arquivos fictícios" --saida "$demo/inventario.json"

printf 'Nota atualizada\n' > "$demo/trabalho/nota.txt"
mv "$demo/trabalho/anexo.txt" "$demo/anexo-retirado.txt"
printf 'Complemento fictício\n' > "$demo/trabalho/complemento.txt"

python3 integridade-arquivos-periciais/inventario.py conferir "$demo/trabalho" \
  --inventario "$demo/inventario.json" --saida "$demo/conferencia.json"
```

Resultado esperado: **1 idêntico, 1 alterado, 1 acrescentado e 1 ausente**. O código de saída é `0` para registro concluído ou conferência sem diferenças, `2` para conferência com diferenças e `1` para falhas de leitura ou gravação. Argumentos inválidos também retornam `2`, com mensagem de uso.

## Referência técnica

NIST IR 8387, *Digital Evidence Preservation: Considerations for Evidence Handlers*. [Publicação do NIST](https://doi.org/10.6028/NIST.IR.8387)
