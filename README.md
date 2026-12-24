# Tempo de ensaio do sermão

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Fontes e exemplos](#fontes-e-exemplos) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Estime a duração de cada bloco e descubra quanto precisa ajustar para caber no horário.

## Mapa de arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

A CLI calcula tempos de fala e pausas a partir do roteiro. O CSV sai diretamente da CLI; a criação de capítulos WebVTT é um passo separado que recebe o relatório JSON.

```mermaid
flowchart TD
  subgraph APP["Componentes do projeto"]
    IN("Roteiro de exemplo<br/>exemplo.json")
    CLI("Entrada e validação<br/>app.py · main")
    CORE("Estimativas e linha do tempo<br/>app.py · run")
    OUT("Relatório JSON<br/>app.py · saída padrão")
    CSV("Exportação por bloco<br/>relatorio_csv.py")
    VTT("Capítulos WebVTT<br/>capitulos.pl")
    IN -->|"fornece blocos e pausas"| CLI
    CLI -->|"aplica opções e calcula duração"| CORE
    CORE -->|"fornece o resultado padrão"| OUT
    CORE -->|"fornece linhas para exportar"| CSV
    OUT -->|"passa o relatório pelo terminal"| VTT
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440;
  class IN,CLI,CORE,OUT,CSV,VTT card;
  style APP fill:#e4e8fb,stroke:#9b8cba,color:#232642;
```

Código e exemplos: [`exemplo.json`](exemplo.json) · [`app.py`](app.py) · [`relatorio_csv.py`](relatorio_csv.py) · [`capitulos.pl`](capitulos.pl).


### Conferir um roteiro sem emitir relatório

Execute `python app.py exemplo.json --validar`. Se os dados estiverem
válidos, o comando termina com código 0 sem imprimir o roteiro, os blocos
ou a duração. Dados inválidos retornam código 2 e um diagnóstico. O comando
aceita `-` para ler de stdin e pode ser combinado com `--estrito` para
recusar campos desconhecidos. Ultrapassar o tempo não torna os dados
inválidos: para conferir a duração, use `--falhar-se-exceder` em outra execução.

## Rodar

Versão de distribuição 0.1.0: veja [instalação limpa, licença, pacote,
reprodução dos testes e retorno a uma versão anterior](docs/RELEASE.md).
O código-fonte usa a licença [MIT](LICENSE).

Use Python 3.10 ou mais recente e execute na raiz do clone. O cálculo principal
não requer pacotes externos; Perl 5 é necessário apenas para a exportação
WebVTT e para os testes dessa exportação.

```bash
python app.py exemplo.json --resumo
python -m unittest discover -v
```

O primeiro comando usa dados fictícios: o ensaio dura **34 segundos**,
com **26 segundos de folga** e **zero de excesso**. O comando não altera
o arquivo. Para ver os blocos, rode o mesmo comando sem `--resumo`.

## Uso

Use os textos reais do ensaio, sua velocidade em palavras por minuto e as pausas em segundos. O resultado arredonda cada bloco para cima e informa folga ou excesso.

Para um bloco só de pausa, informe um nome, `"texto": ""` e um valor positivo
em `pausa_segundos`. O bloco conta zero palavras, mas consome o tempo indicado.

Para guardar um resumo reutilizável ao comparar cenários, use
`python app.py exemplo.json --resumo --mostrar-parametros --simular-ritmo 90`.
O objeto JSON `parametros` registra o ritmo e o limite efetivamente usados,
sem divulgar nomes ou textos dos blocos. A opção não altera o arquivo de
entrada, não muda o formato padrão e não combina com `--csv`.

Para conferir se você digitou os campos corretamente, rode
`python app.py exemplo.json --resumo --estrito`. O exemplo mantém a duração
de 34 segundos. Uma grafia como `pausa_segundo` em vez de
`pausa_segundos` gera um erro que indica o número do bloco sem repetir a chave desconhecida, código 2 e
nenhum relatório. Sem `--estrito`, campos extras continuam aceitos,
por exemplo, anotações usadas por outras ferramentas.

## Separar fala e pausas

Use `python app.py exemplo.json --detalhar-tempos` para ver quanto de cada
bloco corresponde à fala estimada e quanto vem das pausas. O JSON inclui
`fala_segundos` e `pausa_segundos` por bloco e, no total, `total_fala_segundos`
e `total_pausas_segundos`. A fala continua sendo arredondada para cima em cada
bloco. Combine com `--ritmo-minimo` para saber se acelerar a fala pode bastar.
O detalhamento é exclusivo do JSON e não pode ser combinado com `--csv`.

## Marcas de tempo para o ensaio

Para compartilhar só duração total, folga e excesso, use
`python app.py exemplo.json --resumo`. O JSON não inclui os nomes nem a lista
de blocos. Se quiser separar os totais de fala e pausa, acrescente
`--detalhar-tempos`. O resumo conserva o código de saída de
`--falhar-se-exceder` e não combina com `--csv` nem `--linha-do-tempo`.

Use `python app.py exemplo.json --linha-do-tempo` para saber quando começar e
terminar cada bloco no cronômetro. Os campos `inicio_segundos` e
`fim_segundos` contam desde o começo do ensaio e incluem as pausas.
O `excesso_acumulado_segundos` indica quanto o tempo previsto já excede
o limite ao terminar aquele bloco; vale zero até atingir o limite.

Para reservar um marcador no roteiro sem avançar o cronômetro, use um texto
sem palavras e omita a pausa. Este exemplo fictício chega a 60 segundos,
insere um marcador e então ultrapassa o limite em 4 segundos:

```bash
python app.py - --linha-do-tempo <<'JSON'
{"palavras_por_minuto":120,"limite_minutos":1,"blocos":[
  {"nome":"Abertura","texto":"um dois três","pausa_segundos":4},
  {"nome":"Pausa","texto":"","pausa_segundos":54},
  {"nome":"Marcador","texto":"…"},
  {"nome":"Conclusão","texto":"quatro","pausa_segundos":3}
]}
JSON
```

O marcador tem início e fim em 60 segundos e não tem excesso acumulado.
A conclusão vai de 60 a 64 segundos. Para que um bloco sem fala consuma
tempo, indique uma pausa positiva.

A opção combina com `--detalhar-tempos` e `--ritmo-minimo`, mas não com
`--csv`. Sem ela, a saída não muda.

## Ritmo mínimo para caber no tempo

Use `python app.py exemplo.json --ritmo-minimo` para incluir, no relatório
JSON, a menor velocidade inteira de fala que cabe no limite, sem alterar as
pausas e preservando o arredondamento de cada bloco. Se não houver tempo
suficiente nem para o mínimo de um segundo por bloco falado, ou se não
houver palavras para falar, o valor é `null`. Os totais e as pausas continuam
sendo exibidos normalmente. Use o cálculo para decidir se é melhor cortar texto ou reduzir pausas:
ele é uma estimativa matemática, não uma recomendação de velocidade de fala.

## Simular outro ritmo de fala

Use `python app.py exemplo.json --simular-ritmo 120` para comparar outra
velocidade de fala sem editar o roteiro. A opção muda só a estimativa de fala;
pausas e limite permanecem iguais. Funciona com JSON e CSV, inclusive com
`--falhar-se-exceder`. Sem a opção, vale o ritmo do arquivo.

## Simular um limite de tempo

Para testar se o roteiro fictício cabe em 30 segundos, sem editá-lo:

```bash
python app.py exemplo.json --simular-limite-segundos 30 --resumo --falhar-se-exceder
```

A duração continua em 34 segundos, mas o relatório mostra excesso de 4 segundos
e o comando retorna 1. O limite simulado vale também para a linha do tempo
e o ritmo mínimo. Pode ser combinado com `--simular-ritmo`.

## Verificar o limite em scripts

Use `python app.py exemplo.json --falhar-se-exceder` para sinalizar o excesso
pelo código de saída: **0** quando o ensaio cabe (inclusive no limite exato),
**1** quando excede e **2** quando a entrada ou os argumentos são inválidos.
O relatório completo continua na saída quando os dados são válidos, mesmo
com código 1. A opção funciona com JSON e CSV; sem ela, um ensaio válido
continua retornando 0, independentemente da duração.

## Fontes e exemplos

Os exemplos incluem referências bíblicas, perguntas e anotações de demonstração. Consulte o texto e o contexto em uma [tradução publicada pela Sociedade Bíblica do Brasil](https://www.sbb.org.br/traducoes-da-biblia). Para aprofundar, o catálogo da [Nova Bíblia de Estudo Almeida](https://www.sbb.org.br/nova-almeida/biblias-de-estudo/biblia-de-estudo-almeida) e o do [Comentário Bíblico Pentecostal do Novo Testamento, CPAD](https://www.cpad.com.br/comentario-biblico-pentecostal-novo-testamento-/p) ajudam a identificar edições. Registre as páginas verificadas na sua própria consulta.

## Capítulos para uma gravação do ensaio

Gere uma faixa WebVTT com o início e o fim estimados de cada bloco. As pausas
entram na duração do bloco correspondente. Blocos de zero segundos são omitidos.
O exportador usa Perl 5 com o módulo padrão JSON::PP.
Ele aceita até 1.000.000 bytes de JSON pela entrada padrão; acima desse
limite retorna código 2, sem emitir capítulos parciais. A soma do
deslocamento inicial e das durações não pode ultrapassar 2.147.483.647
segundos, limite inteiro portátil deste conversor; acima dele, a exportação
também é recusada sem saída parcial. Títulos com caracteres de controle
inválidos são recusados; tabs e quebras de linha são normalizados.
O relatório JSON gerado pode superar 1 MB mesmo que o roteiro de origem
caiba nesse limite. Nesse caso, divida o roteiro em sessões menores,
exportando cada uma separadamente e aplicando o deslocamento necessário.
O conversor destina-se ao relatório gerado pela CLI; JSON editado à mão
não tem a garantia de detecção de chaves duplicadas (JSON::PP).
Use um arquivo de saída novo, pois o
redirecionamento pode sobrescrever arquivos existentes. Os capítulos
incluem títulos dos blocos; para compartilhar só totais, prefira o resumo.

```sh
python app.py exemplo.json | perl capitulos.pl > ensaio.vtt
```

Se a gravação tiver uma abertura de 30 segundos antes do primeiro bloco, use:

```sh
python app.py exemplo.json | perl capitulos.pl --inicio-segundos 30 > ensaio.vtt
```

O valor deve ser um inteiro de 0 a 86400. Ele desloca todas as marcas sem
alterar a duração dos blocos. Sem a opção, os capítulos começam em zero.

Use o arquivo como faixa de capítulos em um player compatível. Os tempos seguem
a estimativa do roteiro e podem diferir da gravação real.

## Privacidade e limites

A entrada é lida localmente (arquivo regular ou stdin, até 1 MB), sem
alterações nem rede. Diagnósticos de erros de dados não repetem chaves
desconhecidas nem caminhos de entrada. Use `--resumo` para omitir os
nomes dos blocos; JSON detalhado, CSV e WebVTT incluem nomes. O tempo é
uma estimativa, não a duração medida de uma gravação. Os limites da
distribuição estão em [docs/RELEASE.md](docs/RELEASE.md).

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar os tempos de cada bloco do ensaio. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

## Código e roteiro de estudo

Como validar o orçamento de tempo quando há duração estimada e duração fixa? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).
