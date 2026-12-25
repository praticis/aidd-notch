<!-- translation of docs/commands.md, git blob e809833cd14925845ce9dbc53615221d6624d8b0 -->

# Comandos

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../commands.md); onde os dois divergirem, vale o inglês.

| Comando | O que faz |
|---|---|
| `check` | a forma dos dados, as regras, as fichas e as páginas; sai com 1 diante de um achado; `--json` devolve os achados como dados |
| `status` | em que ponto o trabalho está: o que está feito, o que está em andamento com o próximo passo, o que pode começar, o que espera |
| `render` | escreve de novo as páginas a partir dos dados |
| `watch` | escreve de novo as páginas sempre que um arquivo TOML é salvo |
| `step ID N --by WHO` | marca um passo em `state/<ID>.toml`, a menos que o git ignore a prova dele, e escreve de novo as páginas; `--again` marca de novo um passo de um item aberto editado depois da marcação |
| `close ID --by WHO --commit REPO@HASH` | fecha um item, desde que o git tenha cada commit informado, um para cada repositório da ficha, e que eles contenham as provas da ficha; `--no-card` fecha um item que não tem ficha; `close ID --again` registra uma correção feita depois do fechamento |
| `closings A..B` | o que um intervalo acrescenta depois do commit nomeado por um fechamento que o intervalo escreve: trabalho, ou um merge que o git não faz sozinho; sai com 1 diante de um achado; `--json` devolve o resultado como dados |
| `marks` | a marca de cada item e de cada arquivo que uma ficha manda ler |

Só `step`, `close` e `closings` perguntam algo ao git; o `check`, nunca. Para o repositório da raiz, o git a que eles
perguntam é o que contém a pasta do projeto: em um projeto sem git próprio, dentro de uma pasta que outro git contém,
quem responde é esse outro. Quando ele ignora o projeto, rode `git init` na raiz do projeto.

Cada comando sai com 0 quando não tem nada a dizer, 1 diante de um achado, 2 quando o que foi pedido não pode ser feito
(nada é escrito) e 3 quando uma falha inesperada o interrompeu: uma escrita pode ter ficado pela metade, e o `check` diz
como as coisas ficaram. Um leitor que fecha a própria ponta do stdout (`check | head`), e um fluxo fechado antes do
início, não interrompem nada. O `watch` escreve as páginas e diz o que o `check` encontra sempre que os dados ou o
`notch.toml` mudam, e sai com 0 quando é interrompido. Uma escrita do `watch` recusada porque outra escrita segura a
trava é tentada de novo assim que a trava fica livre, mesmo sem nova mudança nos dados; uma recusada por outra causa
espera a próxima mudança.
