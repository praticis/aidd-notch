<!-- translation of docs/state.md, git blob e3bf17c0abaa279d863ba8d72615291fbebca847 -->

# O estado

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../state.md); onde os dois divergirem, vale o inglês.

- `state/<ID>.toml` guarda uma linha para cada passo marcado (`on`, `by`, a `mark` do que o passo diz) e, depois que o
  item é fechado, o fechamento (`on`, `by`, o `item_mark`, os `commits` e, no de um item sem ficha, `no_card = true`).
  Só `step` e `close` o escrevem: uma marcação acrescenta uma linha, e a primeira também a linha `[done]` acima dela.
- Toda escrita segura uma trava: `step`, `close`, `render` e `watch` criam `.aidd-notch.lock` na raiz do projeto e a
  seguram da primeira leitura da escrita até a última página dela. Outra escrita espera por ela no máximo 5 s, depois
  sai com o código 2 nomeando o arquivo; o `watch` o nomeia, continua rodando e tenta de novo assim que a trava fica
  livre. `check`, `status` e `marks` nunca a pegam. Um comando encerrado à força no meio de uma escrita deixa o arquivo
  para trás: quando nenhuma escrita estiver rodando, apague-o. Ponha `.aidd-notch.lock` no `.gitignore` do projeto: uma
  trava commitada por engano trava todos os clones. `step` e `close` perguntam ao git enquanto a seguram, então um git
  lento faz as outras escritas esperarem.
- Uma escrita é julgada antes de ser feita. `step` e `close` montam o novo estado na memória, e não escrevem nada,
  saindo com 2 e um achado por linha, quando o item ficaria com um achado: uma marcação sem a prova, fora de ordem ou em
  uma ficha defasada. Um primeiro `close` também é recusado quando o item aberto já tem um achado.
- Um passo editado depois da marcação é marcado de novo com `step ID N --again`, um passo por vez, já que cada um
  responde só pelo próprio passo; ou, depois que o item é fechado, com `close ID --again`, que marca de novo cada passo
  editado e lê a prova dele nos commits. Um passo posto antes de um marcado, ou um passo marcado retirado, tira do lugar
  as marcações depois dele: a saída é pôr a ficha de volta como era, e `--again` é recusado enquanto uma marcação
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
- Um item que não tem ficha fecha com `close ID --no-card`, depois que todos os itens de que ele depende estiverem
  fechados, e o fechamento nomeia um commit ou, quando o `notch.toml` declara repositórios, no máximo um de cada um
  deles: o arquivo de estado do item tem só o fechamento. Uma ficha escrita para o item depois que ele é fechado é um
  achado, até que se retire a ficha ou o arquivo. Para reabrir o item, apague o arquivo.
- O `step` recusa uma prova que o git ignora, já que nenhum commit a conteria. Um arquivo gerado e commitado é uma prova
  como qualquer outra, e um arquivo que já está no git não é um arquivo ignorado. Sem resposta do git, o passo é
  marcado: é o fechamento que procura o arquivo.
- O `close` consulta o git, por último, sobre cada commit informado, um para cada repositório da ficha: a consulta vai
  ao git da pasta que o `notch.toml` dá ao repositório ou, sem nenhum declarado, ao git que contém a raiz do projeto. O
  comando só aceita um commit, indicado pelo hash, nunca uma branch ou uma tag cujo nome seja esse hash. Uma ficha de
  mais de um repositório precisa que eles estejam declarados. O fechamento é recusado, nunca aceito, quando o git falta
  ou leva mais de 10 s, quando a pasta está fora do git ou, no caso de outro repositório, não é o topo do clone dele, ou
  quando o clone é raso e o commit pode ser mais antigo. O `check` nunca roda o git.
- Em seguida, o `close` procura cada prova, e cada termo, no commit do repositório dela, e recusa o fechamento quando
  algo não está lá, nomeando o commit, o arquivo e o passo. Um commit pode conter menos do que o disco:
  - um arquivo que o git ignora não está em commit nenhum, e um arquivo que um filtro guarda em outro lugar, como faz o
    git LFS, aparece no commit como um ponteiro: faça o commit do próprio arquivo, ou dê ao passo outra prova;
  - um arquivo em um submódulo, ou em um clone dentro da raiz, está nos commits daquele repositório: declare esse
    repositório como um `[[repo]]`;
  - um link só é seguido dentro da pasta do repositório da prova: um que aponta para um caminho absoluto, ou que sobe
    acima dessa pasta, mesmo que seja para voltar, não leva a nenhuma prova: escreva o link com um caminho relativo, que
    não saia dela;
  - um caminho é comparado letra por letra, diferenciando maiúsculas de minúsculas, ainda que um disco possa aceitar
    outra grafia: escreva o caminho como o git o lista;
  - em um clone parcial, o git busca o arquivo; quando não consegue, o fechamento é recusado porque o arquivo não foi
    lido.
- O `close ID --again` lê cada prova da ficha nos commits que o fechamento vai ter, por isso é preciso ter no disco cada
  repositório que tenha uma prova ou cujo commit seja informado de novo. Quando o fechamento tinha um único commit, do
  repositório da raiz, e continua com ele, só são lidas as provas dos passos marcados de novo. Quando falta uma prova
  nos commits mantidos, informe em `--commit` os que a contêm, um para cada repositório. Quando a ficha também muda,
  faça antes o commit da ficha e informe esse commit: o `closings` encontra uma mudança da ficha posterior ao commit
  nomeado. No pull request em que o fechamento foi escrito, não informe outro commit: retire o fechamento e feche de
  novo, porque, para o `closings`, um fechamento escrito por cima de outro é um achado.
- Uma prova que uma ficha mais antiga dá como `../lib/a.py` tem forma inválida, mesmo em uma ficha fechada: declare
  `lib` e o repositório da raiz, nomeie os dois no `repos` da ficha e escreva `lib:a.py`; um item fechado precisa então
  de um `close ID --again` com um `--commit` de cada um.
- `commits` nomeia o commit cuja árvore contém o trabalho que o fechamento atesta. Quando um item fecha no próprio pull
  request, é o último commit da branch antes do fechamento, que um merge commit mantém no histórico; quando fecha depois
  do merge, é o merge. Um pull request com squash ou rebase faz commits novos, então o item dele fecha depois do merge.
- O que vem depois do commit que um fechamento nomeia não está em fechamento nenhum. Quem o encontra é o
  `closings A..B`: `B` é a ponta do trabalho, e `A`, a branch em que ele vai entrar, como em `origin/main..HEAD` depois
  de um `git fetch`, ou em `HEAD^1..HEAD^2` em um CI que faz o checkout do merge de um pull request. O comando julga
  cada fechamento que um commit do intervalo escreve, e também um fechamento de `A` que o intervalo retirou e um merge
  trouxe de volta, e encontra:
  - um commit posterior ao nomeado que muda algo além de estados e páginas (`work-after-closing`);
  - um merge posterior ao commit nomeado que, fora das páginas, não é o que o git faz sozinho (`merge-after-closing`):
    um merge de `A` sem conflito não é um achado;
  - um commit nomeado que nem `A` nem `B` contêm, como acontece depois de um rebase (`closing-commit-lost`);
  - um fechamento que tomou o lugar de outro, escrito no mesmo intervalo (`closing-written-over`).
- A saída de cada caso é retirar o fechamento, em um commit só para isso, e fechar de novo. É a mesma quando se desistiu
  de um conserto depois de reabrir o item, ou quando `A` mudou de lugar a pasta dos estados ou a das páginas depois do
  fechamento. Um item fechado que passa a ter outro id fecha de novo com `close ID --again`, informando em `--commit` o
  commit que dá o id novo, que precisa conter as provas do item. O mesmo vale para cada item fechado quando a pasta do
  projeto muda de lugar dentro do repositório: informe o commit que a muda de lugar.
- O `closings` não encontra um conserto que nunca retirou o fechamento do item, nem um conserto que um
  `close ID --again` registra, nem um fechamento que o intervalo retirou e não escreveu de novo: isso, só quem lê as
  mudanças encontra.
- Um fechamento de trabalho antigo nomeia um commit que `A` já tem: é o caso de um fechamento escrito depois do merge do
  trabalho, ou do fechamento de um item que um projeto já tinha fechado antes de adotar a ferramenta. Um fechamento
  assim vem em um pull request só dele, com nada além de estados e páginas, depois que o roadmap e as fichas de que ele
  precisa estiverem em `A`.
- O `closings` menciona, mas não julga, um fechamento cujos commits são todos de outro repositório. Ele considera o
  repositório inteiro, e não só a pasta do projeto; por isso, um pull request deve fechar itens de um só projeto, todos
  juntos, depois de todo o trabalho do pull request; quando um depende de outro, faça o commit do trabalho dos dois,
  feche aquele de que o outro depende, e só então marque os passos do outro e o feche. O `closings` precisa do histórico
  inteiro e, para um merge, do git 2.41 ou mais novo, e não julga nada quando o git não responde. Rode o `check` junto
  com ele: o `closings` não olha o conteúdo dos arquivos da pasta das páginas, e o `check` encontra o que não é uma
  página.
- `by` é a declaração de quem roda `step` ou `close`, e nada a verifica: uma assinatura no commit nomeia uma chave, não
  quem rodou o comando.
- O `check` não abre de novo a prova de um item fechado: um fechamento com uma prova faltando é recusado, e os arquivos
  podem seguir mudando depois dele. Só `close ID --again` a lê, nos commits.
- O que é prometido: a trava é conferida em um disco local, e é melhor esforço em um disco de rede; uma data posterior a
  hoje é melhor esforço; o calendário, a resposta do git e as provas nos commits são conferidos; um achado do `closings`
  sobre um commit é conferido, e um achado sobre um merge feito por outra versão do git, com outras opções ou por um
  programa de merge, ou que muda um submódulo que os dois lados mudaram, é melhor esforço; não se confere que um commit
  contenha o restante da árvore que foi julgada.
