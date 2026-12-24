<!-- translation of SECURITY.md, git blob 39cbc93efe33479caaff66cd4d315780b00d35b7 -->

# Política de segurança

> Esta página é uma tradução do [original em inglês](../../SECURITY.md); onde os dois divergirem, vale o inglês.

## Versões com suporte

Ainda não há uma versão publicada: só o último commit de `main` tem suporte.

## Como relatar uma vulnerabilidade

Relate-a de forma privada, pelo
[relato privado de vulnerabilidades](https://github.com/praticis/aidd-notch/security/advisories/new) do GitHub. Não
abra uma issue, uma discussão ou um pull request públicos sobre ela.

Diga o que você rodou, em qual commit, o que aconteceu e o que esperava. O que mais ajuda é um projeto mínimo que a
mostre.

## O que conta

A ferramenta lê os arquivos de um projeto, escreve só o estado e as páginas dele (com a trava e o arquivo temporário de
cada escrita) e não roda nada do que uma ficha diz, como dizem os [princípios](../../AGENTS.md#principles) (em inglês).
Ela lê o git, e nunca faz commit, push ou fetch por conta própria; em um clone parcial, o git busca os objetos que ela
lê, como diz [Como rodar e testar](../../AGENTS.md#how-to-run-and-test) (em inglês). Um relato é bem-vindo quando a
ferramenta:

- lê fora da raiz do projeto e dos repositórios que o `notch.toml` dele declara, escreve fora da raiz ou escreve através
  de um link;
- roda algo que os dados de um projeto nomeiam;
- deixa uma página mostrar o que os dados dela não dizem.

O que hoje se sabe estar errado ou faltando está listado em [Onde estamos](../../AGENTS.md#where-we-are) (em inglês).
Um relato de um desses ainda é bem-vindo quando mostra um efeito pior do que a lista diz.

## Resposta

Melhor esforço: o projeto tem um único mantenedor, e nenhum prazo fixo para responder.
