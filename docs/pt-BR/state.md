<!-- translation of docs/state.md, git blob a0ba833e44bcca104c96942fe447b6c6867d0733 -->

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
  nos commits mantidos, informe em `--commit` os que a contêm, um para cada repositório.
- Uma prova que uma ficha mais antiga dá como `../lib/a.py` tem forma inválida, mesmo em uma ficha fechada: declare
  `lib` e o repositório da raiz, nomeie os dois no `repos` da ficha e escreva `lib:a.py`; um item fechado precisa então
  de um `close ID --again` com um `--commit` de cada um.
- `commits` nomeia o commit cuja árvore contém o trabalho que o fechamento atesta. Quando um item fecha no próprio pull
  request, é o último commit da branch antes do fechamento, que um merge commit mantém no histórico; quando fecha depois
  do merge, é o merge. Um pull request com squash ou rebase faz commits novos, então o item dele fecha depois do merge.
- `by` é a declaração de quem roda `step` ou `close`, e nada a verifica: uma assinatura no commit nomeia uma chave, não
  quem rodou o comando.
- O `check` não abre de novo a prova de um item fechado: um fechamento com uma prova faltando é recusado, e os arquivos
  podem seguir mudando depois dele. Só `close ID --again` a lê, nos commits.
- O que é prometido: a trava é conferida em um disco local, e é melhor esforço em um disco de rede; uma data posterior a
  hoje é melhor esforço; o calendário, a resposta do git e as provas nos commits são conferidos; não se confere que um
  commit contenha o restante da árvore que foi julgada.
