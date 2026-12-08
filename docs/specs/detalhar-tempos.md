# Separar fala estimada e pausas no ensaio

- A CLI aceita `--detalhar-tempos` para acrescentar `fala_segundos` e
  `pausa_segundos` por bloco e `total_fala_segundos` e
  `total_pausas_segundos` ao JSON. Os totais devem somar a duração do ensaio.
- Soma-se o tempo de fala já arredondado por bloco. Bloco só de pausa tem
  zero segundos de fala. Mesmo se as pausas excederem o limite, o relatório
  continua disponível e o excesso original permanece inalterado.
- O detalhamento pode acompanhar `--ritmo-minimo`. A combinação com `--csv`
  é rejeitada com código 2 e sem saída parcial; o CSV existente não muda.
- Sem a opção, o JSON, o CSV e a faixa WebVTT mantêm seu comportamento.
