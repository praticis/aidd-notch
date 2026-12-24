<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo/signature-dark.svg">
    <img src=".github/assets/logo/signature-light.svg" alt="Logotipo do aidd-notch: a cabeça de um pica-pau com uma crista vermelha entalhada e um bico vermelho" height="100">
  </picture>
  <br>
  <a href="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml"><img src="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml/badge.svg?branch=main" alt="Situação do CI na branch main"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<!-- translation of README.md, git blob b151e6eb76f4acb000f97c1613f5dc3e80a62d4a -->

> Esta página é uma tradução do [original em inglês](README.md); onde os dois divergirem, vale o inglês.

**O aidd-notch guarda o plano de um projeto como dados.** Os itens de um roadmap, a ficha de execução de cada item e o
estado do trabalho ficam em arquivos TOML; as páginas Markdown que uma pessoa lê são geradas a partir deles; e um comando
diz em que ponto o trabalho está.

Ele existe para o trabalho feito ao longo de muitas sessões, por pessoas e por agentes de IA: a ordem do trabalho, o
estado de cada item e o próximo passo precisam estar no repositório, onde quem chega os lê e segue adiante.

**Situação: fase inicial.** Ainda não há uma versão publicada, e os formatos ainda podem mudar. Este projeto mantém o
próprio roadmap com a ferramenta, na raiz do repositório: o que está feito, em que ponto o trabalho está e o que vem a
seguir estão em [`pages/STANDING.md`](pages/STANDING.md) (em inglês).

## Conteúdo

**Referência**

- [Como é](docs/pt-BR/example.md): um item e um passo de uma ficha, do projeto de exemplo.
- [As peças](docs/pt-BR/pieces.md): o item, a ficha, o estado e as páginas, e quem escreve cada um.
- [Comandos](docs/pt-BR/commands.md): o que cada comando faz, e o que o código de saída dele diz.
- [O `notch.toml` de um projeto](docs/pt-BR/notch-toml.md): as pastas, o idioma, os rótulos, as fatias e os
  repositórios dele.
- [O que o `check` encontra](docs/pt-BR/check.md): cada tipo de achado, da forma dos dados ao que impede uma escrita.
- [O estado](docs/pt-BR/state.md): o que `step` e `close` escrevem, a trava, e o que é prometido.
- [A pasta das páginas](docs/pt-BR/pages-folder.md): o que `render` apaga, o que mantém, e o que impede uma escrita.
- [O que um valor pode conter](docs/pt-BR/values.md): os limites de um texto, e como uma página o mostra.

**Este projeto**

- O próprio roadmap deste projeto, mantido pela ferramenta, e o que vem a seguir:
  [Em que ponto está o trabalho](pages/STANDING.md) (em inglês).
- [Como contribuir](docs/pt-BR/CONTRIBUTING.md): como rodar os testes, e como uma mudança entra.
- [Segurança](docs/pt-BR/SECURITY.md): como relatar uma vulnerabilidade, de forma privada; nunca em uma issue pública.
- MIT, para o código e o logotipo: [Licença](LICENSE) (em inglês).

## Início rápido

Requer Python 3.11 ou posterior, e é testado no Linux com o 3.11, o 3.12, o 3.13, o 3.14 e o 3.15. Onde o `cmarkgfm`, de
que ele depende, não tem um pacote pronto, como hoje no Python 3.15, o `pip` o compila e precisa de um compilador C.
Ainda não há uma versão publicada, então instale a partir de um clone (em um Python gerenciado externamente, PEP 668,
crie e ative um ambiente virtual antes de `pip install .`):

```bash
git clone https://github.com/praticis/aidd-notch.git
cd aidd-notch
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

E em que ponto o trabalho está:

```console
$ aidd-notch --root examples/shelf status
Done: B1
In progress:
  B2 (2 of 4 steps); next step: 3. Withdraw a book without erasing its history.
Can start: B3 (has a card)
Waiting: B4 ← B2, B3; E1 ← B4; E2 ← E1
Sketches (no `done_when`): B5, E3
No card: B4, E1, E2
```

`examples/shelf` é um projeto fictício: oito itens em duas famílias, e três fichas (uma fechada, uma em andamento e uma
escrita e não começada). A pasta `pages/` dele guarda o que `render` gera. `examples/estante` é o gêmeo dele em
espanhol, com pastas de outros nomes e rótulos próprios, dados no `notch.toml` dele, que também lista as fatias e
declara um segundo repositório; um dos itens dele fechou sem ficha, e outro fechou com um commit de cada repositório. Em
um checkout deste repositório, `./notch status` roda a ferramenta do checkout sobre o próprio roadmap deste projeto, sem
nada instalado.

## Como funciona

1. Um item do roadmap diz o que fazer e quando está feito, ou, como esboço, o que lhe falta para ter um fim, em
   `roadmap/<family>.toml`.
2. A ficha de execução dele diz como, passo a passo, cada passo com a prova que deixa, em `cards/<ID>.toml`.
3. `step` marca um passo e `close` fecha o item, em `state/<ID>.toml`: só a ferramenta escreve o estado, e uma pessoa
   só apaga um registro à mão.
4. `render` escreve as páginas Markdown a partir dos dados, e `check` diz o que não se sustenta, da forma dos dados às
   páginas.
5. `status` diz o que está feito, o que está em andamento e o próximo passo dele, o que pode começar e o que espera.
