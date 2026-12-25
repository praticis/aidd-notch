<!-- translation of docs/check.md, git blob da392eabba5af791cdbcad87b136b25667d0ed79 -->

# O que o `check` encontra

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../check.md); onde os dois divergirem, vale o inglês.

- **A forma dos dados:** uma chave que o formato não conhece, uma que falta, um valor de outro tipo e um texto ou uma
  lista fora dos limites ([O que um valor pode conter](values.md)).
- **As regras:** um único modo de um item terminar; dependências que existem e não fecham ciclo; a ficha de um item
  aberto em dia com o item e com o que ela manda ler; passos em ordem; em um item aberto, cada passo marcado com a sua
  prova: o arquivo no lugar, contendo o que o passo pede; cada prova em um repositório que a ficha nomeia. Uma prova só
  mostra que os seus arquivos estão no lugar e contêm os seus termos: o que já estava lá antes do passo não prova nada.
- **O estado:** uma marcação que não corresponde mais ao seu passo (editado, ou deslocado por um passo posto antes dele
  ou retirado); um item fechado e editado depois do fechamento; um fechamento cujos commits não sejam exatamente um
  de cada repositório da ficha; um arquivo de estado sem item, ou sem ficha, salvo o de um item que fechou sem ela; o
  registro de um passo que a ficha não tem, uma data que não existe no calendário (`2026-02-30`) e um arquivo fora da
  única forma que a ferramenta escreve.
- **As páginas:** uma página que não é o que os dados geram agora e uma página que não mostraria o que os dados dizem.
  Cada página passa pelo renderizador do GitHub e tem de ser o texto do gerador com cada valor no seu lugar, e mais
  nada. O achado de uma página aponta onde ela começa a divergir, não o que a quebrou: quando um valor muda, é o valor
  apontado, ou o vizinho que o JSON indica em `other`; um delimitador deixado inerte em outro valor pode fazer com que
  seja apontado um terceiro.
- **Um arquivo que não pode ser lido** como texto, ou que não é um arquivo comum (uma pasta, um FIFO, um link que não
  leva a nada), é um achado no lugar onde está, assim como uma pasta que não pode ser listada.
- **Nada fora da raiz do projeto:** um arquivo ou uma pasta que, por um link, leva para fora da raiz ou para dentro de
  `.git` é um achado no lugar onde está, com o motivo "it resolves outside the project's root" ou "it resolves into
  git's own folder", e nada dele é lido nem mostrado. Na pasta das páginas, é uma entrada que não se consegue dizer se é
  um arquivo; mas no caminho de uma página ou de uma das pastas das páginas, ou onde uma escrita põe a cópia parcial
  dela, é um link que impede a escrita, um achado que não traz nenhum dos dois motivos, e cada página a que se chega por
  ele conta como defasada, porque nenhuma delas é lida. Um caminho que uma ficha indica, para uma prova ou para um
  arquivo que ela manda ler, tem forma inválida quando é absoluto, sobe com `..` ou entra em `.git`. Até aí, é
  conferido; o Windows, uma pasta trocada por um link enquanto é lida e um nome que só o disco conhece são melhor
  esforço; um hard link, um bind mount e um arquivo do projeto que o git ignora parecem um arquivo qualquer e ficam fora
  de alcance.
- **A exceção é uma prova em outro repositório,** que é lida na pasta que o `notch.toml` dá a esse repositório, e em
  nenhuma outra: uma prova que, por um link, leva para fora dessa pasta é um achado, com o motivo "it resolves outside
  its repository". O `check` diz se um arquivo de lá contém um termo, sem mostrar nada do arquivo. Sem um clone nessa
  pasta, o achado é `proof-unreached`, já que ninguém leu a prova, e o `check` sai com o código 1; um passo não marcado
  e um item fechado não precisam de um clone ali. Portanto, configure o CI para fazer o checkout dos
  repositórios lado a lado, nos lugares que o `notch.toml` dá a eles:

  ```yaml
  - uses: actions/checkout@v4
    with: {path: app}
  - uses: actions/checkout@v4
    with: {repository: owner/lib, path: lib}
  - run: aidd-notch --root app check
  ```

  O checkout traz a branch padrão do outro repositório: uma prova que está em um pull request de lá só é encontrada
  depois do merge desse pull request.
- **O que impede uma escrita:** veja [A pasta das páginas](pages-folder.md).
- **Como dados:** `check --json` imprime `{"format": 1, "title", "items", "families", "cards", "pages", "findings"}`,
  cada achado com um `code` estável, seu `file`, seu `place` e seus `params`, na ordem do texto, em ASCII. Cada valor de
  um `place` é um texto: o que a frase do achado escreve, exceto em `read`, que é o número do `[[read]]` contado a
  partir de 1, e em `closed`, que fica vazio; quando o valor nos dados não é um texto (um `id` dado como lista), isso é
  melhor esforço. Um código nunca é reaproveitado; cada um tem um tipo (`shape`, `rule`, `page`, `commit`, `range`),
  definido em `src/aidd_notch/findings.py`. A partir da primeira versão publicada, os códigos e as chaves de `[labels]`
  mantêm o nome. Um código ou parâmetro novo é um acréscimo; o `format` só muda quando um campo muda de sentido ou deixa
  de existir. O `closings --json` imprime `{"format": 1, "judged", "elsewhere", "findings"}`: o arquivo de estado de
  cada fechamento julgado, o de cada fechamento cujos commits são todos de outro repositório, e os achados, na mesma
  forma, do tipo `range`.
