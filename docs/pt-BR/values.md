<!-- translation of docs/values.md, git blob ab2de9a664eb85fca3fffd53c3396d1876d15b7d -->

# O que um valor pode conter

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../values.md); onde os dois divergirem, vale o inglês.

- Todo texto é uma linha só: sem quebra de linha, e sem caractere de controle ou invisível (as categorias Cc, Cf, Zl e
  Zp do Unicode 15.0, como uma tabela fixa: a mesma em todo Python).
- Um `title` tem no máximo 60 caracteres, e qualquer outro texto no máximo 160, contados em pontos de código do valor
  como está escrito, Markdown incluído.
- Uma lista tem no máximo 6 entradas em `done_when` e em `sketch`, 12 passos, e 5 em `do_not` e em `stop_if`.
  `done_when`, `sketch`, `step` e a `proof` de um passo nunca ficam vazios.
- `done_when` é sempre uma lista, mesmo de uma condição só: um texto ali é um achado de forma. Escreva
  `done_when = ["…"]`; um item fechado convertido assim registra isso com `close ID --again`. O `about` do mapa e de uma
  família é opcional, e uma página sem ele não mostra linha alguma para ele.
- Um texto fora desses limites é um achado de forma: o `check` sai com o código 1 sem olhar as páginas, e `render`,
  `status`, `step` e `close` saem com 2 até que ele seja corrigido.
- Na página, um valor é texto em linha que mostra o que diz: sem HTML nem comentário, sem texto riscado, sem imagem,
  sem título de link nem link sem texto, sem nota de rodapé, sem definição de link e sem caractere de controle ou
  invisível, mesmo um escrito como referência, como `&#8203;`. Um termo de `proof_has` é renderizado como código que
  contém exatamente o termo.
- Uma `note` é parte do item dela: editá-la deixa defasada a ficha de um item aberto, e o fechamento de um item fechado,
  como qualquer outra edição.
- A marca de um item vem do que o item diz, não de onde ele está: o `slice` dele não faz parte dela, e passar um item
  para outra fatia não deixa nenhuma ficha defasada.
- Em um arquivo de estado, quem (`by`) é uma palavra em minúsculas, como `agent` ou `author`; uma data é escrita
  `YYYY-MM-DD` em dígitos ASCII; um passo é o número dele como a ficha o conta (`1`, nunca `01`); uma marca tem 8
  dígitos hexadecimais.
- Quem lê o TOML é o Python que roda a ferramenta; por isso, escreva TOML 1.0, que todo Python lê. O Python 3.15 também
  aceita o TOML 1.1, como `\x41` em um texto ou uma tabela em linha escrita em várias linhas, e um Python mais antigo
  recusa, como TOML inválido, um arquivo que use essas novidades.
- O que é prometido: as páginas são conferidas contra o cmark-gfm 2025.10.22 com as extensões e as notas de rodapé do
  GitHub. Quão larga uma linha parece em uma tela é melhor esforço. A matemática do GitHub, que o cmark-gfm não conhece,
  não é conferida.
