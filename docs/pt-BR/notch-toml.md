<!-- translation of docs/notch-toml.md, git blob c35de773079a0a68ce95e29c2bb4a8f546f667b2 -->

# O `notch.toml` de um projeto

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../notch-toml.md); onde os dois divergirem, vale o inglês.

Opcional, na raiz do projeto; sem ele, tudo é como em [As peças](pieces.md). Enquanto ele tiver um achado, nenhuma pasta
é lida: o `check` não conta nenhum item e diz só o que está errado nele, e um comando que lê os dados se recusa. As
chaves dele são fechadas: um projeto não nomeia nenhuma chave, código, lacuna ou página própria.

- `[paths]`: `roadmap`, `cards`, `state` e `pages`, cada um uma pasta relativa à raiz, em ASCII, sem nenhuma parte
  oculta por um ponto, nenhuma igual a outra nem dentro de outra. O mapa é `<roadmap>/map.toml`.
- `language`: uma tag de idioma como `es` ou `pt-BR`; `en` por padrão, e qualquer tag cuja primeira parte seja `en`, em
  maiúsculas ou minúsculas, é inglês.
- `[labels]`: as palavras das páginas, por chave: o catálogo é `src/aidd_notch/labels.py`, com o inglês e as lacunas de
  cada uma (`{done} of {total} steps`). Em inglês, um projeto muda os rótulos que quiser; em outro idioma, ele dá todos
  os rótulos. Um rótulo que então falte é um achado que não interrompe nada, e a página mostra o inglês até ele chegar:
  uma versão publicada que acrescenta um rótulo o nomeia. Uma lacuna é preenchida com uma contagem, uma data ou ids,
  nunca com um texto que uma pessoa escreveu. Um rótulo não concorda com a contagem: `{n} items` diz `1 items`, e um
  rótulo em outro idioma fica melhor redigido de modo a não precisar disso (`ítems: {n}`).
- `[[repo]]`: cada repositório que uma ficha pode nomear, com o `name` e o `path` dele a partir da raiz (`.` para o da
  própria raiz). Com eles declarados, uma ficha que nomeia outro é um achado, e o `close` recusa um commit de um
  repositório cujo caminho não é `.`, até que uma versão publicada posterior chegue a ele.

Um rótulo é texto do gerador, não um valor: ele é conferido quando é lido, contra uma forma, e o `check` nunca o passa
pelo renderizador.

- **A forma:** letras de qualquer sistema de escrita e os sinais combinantes delas, dígitos e espaços simples, nunca nas
  pontas; da pontuação ASCII, só `,.;:'()?!-`, e qualquer pontuação que não seja ASCII; começa com uma letra, `(` ou uma
  pontuação dessas; nenhum `www`, em maiúsculas ou minúsculas; nenhuma das letras nem dos sinais combinantes que uma
  página não mostra (o `Default_Ignorable_Code_Point` do Unicode 15.0, como os seletores de variação e o preenchedor
  Hangul); no máximo 160 caracteres; lido com as lacunas como dígitos, não começa como uma lista começaria
  (`{n}. {done}`). De propósito, a regra sobre listas é mais ampla que o dano: ela recusa também `{n}.º`.
- **O que é prometido:** uma varredura nos testes põe cada candidato da forma em cada lugar onde o gerador põe um
  rótulo, e não encontra nenhuma página mudada, contra o cmark-gfm fixado; as outras letras, e a pontuação que não é
  ASCII além de `¡ ¿ « » — … “ ”`, são melhor esforço; os atalhos de emoji do GitHub (`:ok:`) e a matemática, que o
  cmark-gfm não renderiza, não são conferidos, nem em um rótulo nem em um valor.
- **O idioma:** `status`, os achados e as recusas falam inglês, seja qual for o idioma: só os rótulos mudam, e o
  `check --json` é o que uma máquina lê.
