<!-- translation of docs/pieces.md, git blob 2d97da27dda775b57b7993b2b9305777aa69a94e -->

# As peças

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../pieces.md); onde os dois divergirem, vale o inglês.

| Peça | Onde | Quem a escreve |
|---|---|---|
| **O item:** o que fazer, e quando está feito | `roadmap/<family>.toml` | quem planeja |
| **A ficha de execução:** como fazer, passo a passo, cada passo com a prova que deixa | `cards/<ID>.toml` | escrita antes de o item começar |
| **O estado:** os passos marcados, e o fechamento | `state/<ID>.toml` | só a ferramenta, por meio de `step` e `close` |
| **As páginas** | `pages/` | ninguém: elas são geradas |

O id de um item é formado por letras maiúsculas e dígitos ASCII, em partes unidas por `-`, `.` ou `_`; o primeiro
caractere é uma letra, e o último, um dígito: `B1`, `E4-2`, `FE_1`. Como dá nome a arquivos, o id não pode ser um nome
que o Windows reserva para um dispositivo (`COM1`).

Um item não guarda estado, e a ficha dele também não: o arquivo de estado diz quais passos estão marcados e se o item
está fechado. Um item que não precisa de ficha fecha sem nenhuma, com `close ID --no-card`: o estado dele é só o
fechamento. Pessoas escrevem os itens e as fichas; só a ferramenta escreve o estado. As pastas são estas, a menos que o
`notch.toml` do projeto indique outras (veja [O `notch.toml` de um projeto](notch-toml.md)).
