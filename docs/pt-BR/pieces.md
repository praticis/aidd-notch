<!-- translation of docs/pieces.md, git blob 3a08da20b7862518162a98aa8d250724a5cbc19f -->

# As peças

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../pieces.md); onde os dois divergirem, vale o inglês.

| Peça | Onde | Quem a escreve |
|---|---|---|
| **O item:** o que fazer, e quando está feito | `roadmap/<family>.toml` | quem planeja |
| **A ficha de execução:** como fazer, passo a passo, cada passo com a prova que deixa | `cards/<ID>.toml` | escrita antes de o item começar |
| **O estado:** os passos marcados, e o fechamento | `state/<ID>.toml` | só a ferramenta, por meio de `step` e `close` |
| **As páginas** | `pages/` | ninguém: elas são geradas |

Um item não guarda estado, e a ficha dele também não: o arquivo de estado diz quais passos estão marcados e se o item
está fechado. Pessoas escrevem os itens e as fichas; só a ferramenta escreve o estado. As pastas são estas, a menos que
o `notch.toml` do projeto indique outras (veja [O `notch.toml` de um projeto](notch-toml.md)).
