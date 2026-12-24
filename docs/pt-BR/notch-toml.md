<!-- translation of docs/notch-toml.md, git blob 60b36047fe02b03b5ef1de4486a4c72f0bf77f16 -->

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
- `slices`: a lista das fatias em que um projeto divide o roadmap, cada uma com um nome feito de letras, dígitos, `.`,
  `_` e `-`. Um item diz qual é a dele com `slice = "…"`, que a página da família dele mostra; uma fatia fora da lista é
  um achado.
- `[[repo]]`: cada repositório que uma ficha pode nomear, com o `name` e o `path` dele a partir da raiz: `.`, que só um
  repositório pode ter, para o da própria raiz; `../lib` ou `vendor/lib` para um ao lado da raiz ou dentro dela; `..`
  para um que a envolve. Um caminho tem uma única forma: não começa com `./` nem termina com `/`. Cada repositório é um
  clone à parte: uma pasta do repositório da raiz não se declara, e os arquivos dela são do repositório da raiz. Com
  algum repositório declarado, uma ficha que nomeia outro é um achado.

Uma prova no repositório da raiz é um caminho, sem prefixo; uma em outro repositório é `repo:path`, com o caminho
contado a partir da pasta que o `notch.toml` dá a esse repositório: `lib:src/api.py`. Com algum `[[repo]]` declarado, a
ficha nomeia em `repos` o repositório de cada prova, inclusive o da raiz, que então é declarado com o caminho `.`. Em
uma ficha aberta, uma prova na pasta de um repositório que fica dentro de outro leva o prefixo do de dentro: com `lib`
em `vendor/lib`, `vendor/lib/a.py` se escreve `lib:a.py`. Um arquivo que a ficha manda ler está sempre dentro da raiz do
projeto.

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
