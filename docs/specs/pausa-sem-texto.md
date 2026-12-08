# Blocos de pausa sem texto falado

Uma pausa planejada deve ser registrada sem preencher o texto com pontuação artificial.

- `texto` deve continuar presente e ser uma string. Aceitar texto vazio ou só com espaços quando `pausa_segundos` for positivo.
- Um bloco silencioso soma zero palavras e exatamente o tempo da pausa. A pausa continua reduzindo o tempo livre e o tempo disponível para fala.
- Texto vazio sem pausa positiva, nome vazio e texto ausente ou de outro tipo continuam sendo erros.
- Os formatos de saída permanecem os mesmos.
