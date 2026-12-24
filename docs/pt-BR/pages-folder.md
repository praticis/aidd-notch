<!-- translation of docs/pages-folder.md, git blob 1f647499cb1819523331ce2c6e523887202475c3 -->

# A pasta das páginas

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../pages-folder.md); onde os dois divergirem, vale o inglês.

A pasta das páginas é da ferramenta. O `render` apaga só os arquivos que têm a forma de uma página (`ROADMAP.md`,
`STANDING.md`, `roadmap/<file>.md`, `cards/<ID>.md`, em maiúsculas ou minúsculas, e os `.partial` deles) e que os dados
não geram agora, depois escreve cada página inteira; qualquer outro arquivo fica. O `check` nomeia cada arquivo comum
ali que os dados não geram, e diz quais o `render` apaga e quais mantém. Uma entrada ali que não se consegue dizer se é
um arquivo, como um link circular, um que leva a uma pasta sem permissão de acesso ou um que leva para fora da raiz do
projeto, e cujo alvo nunca é lido nem muda a resposta, é um achado no lugar onde está, e
`render`, `step` e `close` se recusam enquanto houver uma entrada assim em uma pasta que o `render` lista. Um nome que
começa com ponto (um `.DS_Store`) fica e não é nomeado. **Um arquivo escrito à mão com a forma de uma página é
apagado:** um `pages/roadmap/README.md` é a página de uma família `readme`, e um `pages/cards/adr-0001.md` é a de um
item `ADR-0001` ([a forma de um id](pieces.md)). Mesmo sem `notch.toml`, o `render` não apaga mais um arquivo que não é
página, e o `check` não nomeia mais um oculto.

`render`, `step` e `close` não escrevem nada, nem o estado, e saem com o código 2 nomeando o caminho quando algo impede
a escrita deles, o que o `check` diz antes: um link simbólico em qualquer ponto do caminho de uma página ou de um
estado, da raiz para dentro; um arquivo onde deveria estar uma das pastas das páginas; uma pasta onde deveria estar uma
página; um link ou uma pasta onde uma escrita põe a cópia parcial dela. Uma pasta trocada por um link enquanto uma
escrita roda é melhor esforço. Uma pasta onde deveria estar um estado, ou um link que, no caminho de um estado, leva
para fora da raiz do projeto, é, primeiro, um estado que não se lê, um achado de
forma: o `check` o nomeia, e os três se recusam como diante de qualquer achado assim.

O `file` de uma família é ASCII em minúsculas: em um disco que não distingue `Base.md` de `base.md` (macOS, Windows), o
git mantém o nome antigo de um arquivo renomeado só na caixa das letras, e o CI vê outra página. Um projeto que tinha um
`file` em maiúsculas o renomeia uma vez com `git mv`.
