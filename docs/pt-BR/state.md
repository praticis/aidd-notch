<!-- translation of docs/state.md, git blob 6c89058d26f46364b453888464fefbeb0106001f -->

# O estado

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../state.md); onde os dois divergirem, vale o inglês.

- `state/<ID>.toml` guarda uma linha para cada passo marcado (`on`, `by`, a `mark` do que o passo diz) e, depois que o
  item é fechado, o fechamento (`on`, `by`, o `item_mark`, os `commits`). Só `step` e `close` o escrevem: uma marcação
  acrescenta uma linha, e a primeira também a linha `[done]` acima dela.
- Toda escrita segura uma trava: `step`, `close`, `render` e `watch` criam `.aidd-notch.lock` na raiz do projeto e a
  seguram da primeira leitura da escrita até a última página dela. Outra escrita espera por ela no máximo 5 s, depois
  sai com o código 2 nomeando o arquivo; o `watch` o nomeia, continua rodando e tenta de novo assim que a trava fica
  livre. `check`, `status` e `marks` nunca a pegam. Um comando encerrado à força no meio de uma escrita deixa o arquivo
  para trás: quando nenhuma escrita estiver rodando, apague-o. Ponha `.aidd-notch.lock` no `.gitignore` do projeto: uma
  trava commitada por engano trava todos os clones.
- Uma escrita é julgada antes de ser feita. `step` e `close` montam o novo estado na memória, e não escrevem nada,
  saindo com 2 e um achado por linha, quando o item ficaria com um achado: uma marcação sem a prova, fora de ordem ou em
  uma ficha defasada. Um primeiro `close` também é recusado quando o item aberto já tem um achado.
- Um passo editado depois da marcação é marcado de novo com `step ID N --again`, um passo por vez, já que cada um
  responde só pelo próprio passo; ou, depois que o item é fechado, com `close ID --again`, que marca de novo cada passo
  editado e reabre a prova dele. Um passo posto antes de um marcado, ou um passo marcado retirado, tira do lugar as
  marcações depois dele: a saída é pôr a ficha de volta como era, e `--again` é recusado enquanto uma marcação
  corresponder a outro passo.
- Uma marcação que pula um único passo faltante se conserta marcando esse passo. Se pula dois, marcar qualquer um deles
  é recusado: apague a linha da marcação, depois marque os passos em ordem.
- As marcas sozinhas não distinguem algumas mudanças de uma edição: um passo movido e editado ao mesmo tempo, e um passo
  marcado retirado sem marcação depois dele, cujo lugar o passo seguinte ocupa. Leia o passo de novo antes do `--again`.
- O `close ID --again` consolida uma correção: ele mantém quando e por quem o item foi feito, e os commits dele, a menos
  que se informem commits novos; o git registra quem a consolidou. Trabalho feito depois do fechamento é um item novo;
  um conserto do que um fechamento atestou retira antes o fechamento, depois fecha de novo.
- Nenhum comando remove um registro: apague a linha de uma marcação, ou as linhas do fechamento de `[closed]` para baixo
  com a linha em branco acima delas, ou o arquivo quando não sobrar registro, ou traga o arquivo de volta do git; o
  `check` exige que o resto siga a forma da ferramenta.
- Uma data é um dia do calendário, e `step` e `close` recusam uma posterior a hoje pelo relógio da máquina; o `check`
  não lê o relógio.
- O `close` pergunta ao git, por último, se cada commit informado existe, e só aceita um objeto que seja um commit. Ele
  pergunta ao git que contém a raiz do projeto, tanto para um `REPO` que a ficha nomeia quanto para uma ficha de um só
  repositório. Quando o git falta ou leva mais de 10 s, a raiz está fora do git, o clone é raso e o commit pode ser
  mais antigo, ou a ficha nomeia mais de um repositório, o repositório do commit não pode ser alcançado, e o fechamento
  é recusado, nunca aceito. O `check` nunca roda o git.
- `commits` nomeia o commit cuja árvore contém o trabalho que o fechamento atesta. Quando um item fecha no próprio pull
  request, é o último commit da branch antes do fechamento, que um merge commit mantém no histórico; quando fecha depois
  do merge, é o merge. Um pull request com squash ou rebase faz commits novos, então o item dele fecha depois do merge.
- `by` é a declaração de quem roda `step` ou `close`, e nada a verifica: uma assinatura no commit nomeia uma chave, não
  quem rodou o comando.
- A prova de um item fechado não é aberta de novo: um fechamento com uma prova faltando é recusado, e os arquivos podem
  seguir mudando depois dele.
- O que é prometido: a trava é conferida em um disco local, e é melhor esforço em um disco de rede; uma data posterior a
  hoje é melhor esforço; o calendário e a resposta do git são conferidos; não se confere que um commit informado
  contenha a árvore que foi julgada.
