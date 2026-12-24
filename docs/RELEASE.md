# Distribuição 0.1.0

Versão de código-fonte para professores e pregadores que desejam estimar
tempo de fala e pausas, conferir o limite e exportar JSON, CSV e capítulos.
Não grava áudio, não mede a fala real e não publica dados em serviços remotos.

## Instalação e distribuição

Requisitos: Python 3.10+ (biblioteca padrão); para WebVTT, Perl 5 com
JSON::PP. A versão de distribuição é validada em Linux x86-64; outros
ambientes não foram verificados para este pacote. Use runtimes mantidos
e atualizados pelo sistema operacional.

A partir da raiz do projeto, execute:

```sh
python -m unittest discover -v
python tools/release.py ensaio-tempo-sermao-0.1.0.zip
sha256sum ensaio-tempo-sermao-0.1.0.zip
```

O ZIP contém apenas fontes, documentação, testes, exemplo fictício e
licença. Não inclui runtimes, dependências instaladas, dados do usuário
nem executáveis. O empacotador usa lista fixa, ordem e metadados
determinísticos e não sobrescreve arquivos. Dois pacotes produzidos com
as mesmas fontes e runtime são comparados em teste; outras versões de
compressor podem produzir bytes diferentes.

Extraia em uma pasta nova e execute `python app.py --version` e
`python app.py exemplo.json --resumo` nela. Resultado esperado: 34
segundos, folga de 26 e excesso zero. `python -m unittest discover -v`
testa a distribuição, inclusive a reconstrução do pacote e a execução
do CLI extraído. Para voltar a uma versão anterior, extraia sua cópia
verificada em outra pasta e execute os comandos dessa versão; os
roteiros originais não são modificados pela ferramenta.

## Direitos e privacidade

O código, a documentação autoral e o exemplo fictício são distribuídos
sob a licença [MIT](../LICENSE) existente, preservando o aviso de
copyright. Não são distribuídos textos bíblicos, gravações, traduções ou
comentários de terceiros; as referências externas são apenas indicações
de consulta. Python e Perl/JSON::PP são instalados separadamente e têm
seus próprios termos e avisos (não são redistribuídos por este pacote).
O usuário deve ter permissão para processar os roteiros que fornece.

O processamento é local, somente leitura, sem rede ou telemetria.
Arquivos regulares e stdin são aceitos; o limite de leitura é 1 MB.
Links para arquivos regulares são permitidos. O usuário controla os
caminhos; a ferramenta não é um sandbox. O resumo não inclui os nomes
dos blocos, mas os relatórios completos e capítulos incluem nomes e
podem revelar informação privada. Não inclua conteúdo sensível em
argumentos do terminal. Diagnósticos de dados rejeitados não repetem
chaves arbitrárias nem caminhos de leitura. Saídas redirecionadas pelo
shell ficam sob responsabilidade do usuário: use destino novo.

## Desempenho

Medição local em Linux x86-64, Python 3.12.16, 10 repetições por volume,
dados inteiramente fictícios; mediana do cálculo em memória com ritmo
mínimo e linha do tempo, sem leitura ou escrita. Não é garantia de
tempo de execução do terminal completo.

| Blocos | Bytes JSON | Mediana (ms) |
| ---: | ---: | ---: |
| 10 | 1512 | 0,05 |
| 100 | 14652 | 0,44 |
| 1000 | 146952 | 4,64 |
| 5000 | 738952 | 21,27 |

Reproduza com `python tools/benchmark.py`. Os resultados variam com a
máquina e a estrutura do roteiro.
