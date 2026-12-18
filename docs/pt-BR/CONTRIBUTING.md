<!-- translation of CONTRIBUTING.md, git blob ba0c7e62751ea6a17d6bbfdd823ec47ae9d85df3 -->

# Como contribuir com o aidd-notch

> Esta página é uma tradução do [original em inglês](../../CONTRIBUTING.md); onde os dois divergirem, vale o inglês.

As regras para um pull request, de qualquer pessoa, estão no [`AGENTS.md`](../../AGENTS.md) (em inglês):

- Para todo pull request: [Toda mudança](../../AGENTS.md#every-change) (em inglês).
- Para um pull request de quem não é mantenedor do projeto:
  [Um pull request de fora](../../AGENTS.md#a-pull-request-from-outside) (em inglês).

O que se pede de uma mudança feita dentro do projeto também está lá. Esta página diz por onde começar.

## O que ajuda

- **Um defeito:** abra uma issue com o comando que você rodou, o que ele imprimiu (`check --json` devolve os achados
  como dados) e o que você esperava. O que mais ajuda é uma cópia de um projeto de exemplo reduzida ao mínimo que
  mostra o caso.
- **Uma necessidade que o formato não atende:** abra uma issue que a apresente como uma capacidade, com um caso em um
  projeto de exemplo, como pedem os [princípios](../../AGENTS.md#principles) (em inglês).
- **Uma frase enganosa,** no README, em `docs/` ou em uma página: um pull request que a corrija. Uma mudança em uma
  página que tem traduções (o README, uma página de `docs/`, este guia ou a política de segurança) traz junto as
  traduções correspondentes, os `README.<lang>.md` e as de `docs/<lang>/`, ou pede aos mantenedores que as tragam.

## Antes de uma mudança

- Como instalar, rodar os testes e conferir os exemplos: [Como rodar e testar](../../AGENTS.md#how-to-run-and-test)
  (em inglês).
- Onde fica cada parte do código: [Estrutura](../../AGENTS.md#layout) (em inglês).
- Como deve ser uma mudança e o que se pede de uma feita dentro do projeto:
  [Para quem contribui](../../AGENTS.md#for-contributors-people-or-agents) (em inglês).
- Como se fecha um item do roadmap deste projeto: [Como um item é fechado](../../AGENTS.md#how-an-item-closes)
  (em inglês).
- Em que ponto está o trabalho, e o que vem a seguir: [`pages/STANDING.md`](../../pages/STANDING.md) (em inglês).

## Um pull request seu

- Rode o que o CI roda e, antes de dar push,
  `python tools/check_pull_request.py --range upstream/main..HEAD --title "…"`, com `upstream` sendo o remote deste
  repositório: o `main` de um fork pode estar atrasado. O que o CI roda está em
  [Como rodar e testar](../../AGENTS.md#how-to-run-and-test) (em inglês).
- O editor web do GitHub assina o commit, mas troque o assunto que ele propõe, `Update <file>`, por um que siga a regra.
- Toda execução do CI em um pull request vindo de um fork espera um mantenedor aprová-la, e um pull request com
  conflito não roda verificação alguma.
- Uma mudança que traz traduções tem cada uma revisada, no idioma dela, por um agente de IA que não a escreveu, e a
  descrição do pull request diz quem revisou cada tradução, e em qual commit. Sem as traduções, um mantenedor as pede
  uma vez; se você disser que não pode trazê-las, ou não responder em 14 dias, um mantenedor pode acrescentá-las à
  branch do pull request e, depois desse silêncio, também marcá-lo como pronto. Deixe o pull request aberto a edições de
  mantenedores: é a caixa do GitHub que deixa dar push nessa branch quem tem acesso de escrita a este
  repositório, e que um fork feito na sua conta pessoal tem.
