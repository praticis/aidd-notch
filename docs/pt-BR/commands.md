<!-- translation of docs/commands.md, git blob d3fef2d8262714d24750646d7c4c2ed0ded156de -->

# Comandos

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../commands.md); onde os dois divergirem, vale o inglês.

| Comando | O que faz |
|---|---|
| `check` | a forma dos dados, as regras, as fichas e as páginas; sai com 1 diante de um achado; `--json` devolve os achados como dados |
| `status` | em que ponto o trabalho está: o que está feito, o que está em andamento com o próximo passo, o que pode começar, o que espera |
| `render` | escreve de novo as páginas a partir dos dados |
| `watch` | escreve de novo as páginas sempre que um arquivo TOML é salvo |
| `step ID N --by WHO` | marca um passo em `state/<ID>.toml` e escreve de novo as páginas; `--again` marca de novo um passo de um item aberto editado depois da marcação |
| `close ID --by WHO --commit REPO@HASH` | fecha um item, desde que o git tenha cada commit informado; `close ID --again` registra uma correção feita depois do fechamento |
| `marks` | a marca de cada item e de cada arquivo que uma ficha manda ler |

Cada comando sai com 0 quando não tem nada a dizer, 1 diante de um achado, 2 quando o que foi pedido não pode ser feito
(nada é escrito) e 3 quando uma falha inesperada o interrompeu: uma escrita pode ter ficado pela metade, e o `check` diz
como as coisas ficaram. Um leitor que fecha a própria ponta do stdout (`check | head`), e um fluxo fechado antes do
início, não interrompem nada. O `watch` escreve as páginas e diz o que o `check` encontra sempre que os dados ou o
`notch.toml` mudam, e sai com 0 quando é interrompido. Uma escrita do `watch` recusada porque outra escrita segura a
trava é tentada de novo assim que a trava fica livre, mesmo sem nova mudança nos dados; uma recusada por outra causa
espera a próxima mudança.
