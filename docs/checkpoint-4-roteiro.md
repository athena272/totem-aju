# Roteiro do vídeo do Checkpoint 4 (cerca de 5 min 30 s)

Este roteiro é para gravar a tela com a voz por cima. Cada bloco diz o que abrir, o que fazer, os comandos e o que falar. As falas estão em frases curtas, para soar natural. Leia em voz alta uma vez antes de gravar e troque qualquer palavra que não seja sua.

## O que o professor pediu (feedback do Check-in 3)

Testar mudanças de parâmetros no K-Means e no Random Forest, mostrar a matriz de confusão e outras análises. O vídeo responde a isso nos blocos 4, 5 e 6.

## A regra de ouro do vídeo

O dataset que temos hoje é **sintético** (4 sinalizadores fictícios: alice, bruno, carla e diego). Ele valida o método, mas não mede o reconhecimento de Libras de verdade. Diga isso com naturalidade e mais de uma vez. Quem diz o limite antes do professor perguntar sai bem na foto. Quem apresenta 100% como resultado final sai mal.

---

## Antes de gravar (faça hoje à noite)

### 1. Ambiente

Abra o PowerShell na pasta do projeto e rode:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
totem-sweep --help
```

Se o `totem-sweep --help` mostrar a ajuda, está pronto. Sem o `pip install -e .`, o comando `totem-sweep` não existe no seu ambiente.

A feature já está na `main` (PR #6 mergeado). Antes de gravar, confirme que está na `main` atualizada com `git switch main` e `git pull`.

### 2. Resultado completo já pronto

Já existe uma varredura completa feita neste computador, na pasta `models\sweeps\20261116T034603Z_mean`. Ela tem todas as configurações (K-NN com K = 1, 3, 5, 7, 11 e 15; Random Forest com 10, 50, 100, 200 e 500 árvores; K-Means com 26, 52 e 104 clusters). Leva cerca de 1 minuto para rodar, então não vale a pena fazer ao vivo. Se quiser refazer, rode `totem-sweep` e anote o nome da pasta nova (a mais recente em `models\sweeps`), mas os números da fala precisam ser os dela.

Para abrir a pasta mais recente sem procurar:

```powershell
Invoke-Item (Get-ChildItem models\sweeps -Directory | Sort-Object Name -Descending | Select-Object -First 1).FullName
```

### 3. Ensaio

Faça o vídeo inteiro uma vez sem gravar. Confira especialmente:

- a webcam abre no `totem-menu` e você consegue escolher categoria e assunto com os dedos;
- o comando curto do bloco 4 termina em cerca de 30 segundos;
- o `summary.md` abre no Cursor e o preview (Ctrl+Shift+V) mostra as figuras.

### 4. Arrumar a tela

- Feche abas, e-mails e conversas. Silencie notificações.
- Aumente a fonte do terminal (Ctrl + roda do mouse) até ler de longe.
- Deixe o terminal numa pasta que não mostre nada pessoal no caminho, se possível.
- Prepare 3 janelas: terminal A, terminal B e o navegador. Alterne com Alt+Tab.

---

## Bloco 1. Abertura (0:00 a 0:30)

**Na tela:** a página do repositório no GitHub (README), rolando devagar até a seção "Como funciona".

**Fale:**

> Olá, professor. Somos a equipe do Totem Aju. É um totem de turismo em Libras para turistas surdos em Aracaju. No último check-in, o senhor sugeriu testar parâmetros no K-Means e no Random Forest e mostrar a matriz de confusão. Neste vídeo, mostro isso funcionando.

## Bloco 2. O totem funcionando (0:30 a 1:30)

**Prepare:** abra dois terminais.

Terminal A (site do totem):

```powershell
cd preview
python -m http.server 8080
```

Terminal B (menu por dedos, na raiz do projeto, com o ambiente ativado):

```powershell
totem-menu
```

**No navegador:** abra `http://localhost:8080`. Deixe o navegador de um lado e a janela da câmera do `totem-menu` do outro.

**Faça, nesta ordem:**

1. Mostre as quatro categorias na tela: Serviços, Transporte, Pontos turísticos e Perguntas.
2. Na janela da câmera, levante **3 dedos** e segure a mão parada por cerca de 1 segundo. A barra de "segurando" enche e o site abre "Pontos turísticos".
3. Levante **2 dedos** e segure. O site mostra a resposta sobre a Orla.
4. Clique no botão amarelo **Ver em Libras**. Se o avatar pedir, clique no texto da resposta para ele sinalizar.
5. Feche a mão (**punho**) e segure. O site volta para as categorias.
6. Na janela da câmera, aperte `q` para encerrar. Pare o servidor do terminal A com Ctrl+C.

Dicas: abaixe a mão entre um gesto e outro. Para repetir o mesmo número, também precisa abaixar. Mantenha o fundo simples atrás de você.

**Fale:**

> Esta é a interface do totem. A pessoa escolhe a categoria e o assunto levantando os dedos, e segura a mão por um segundo para confirmar. A resposta aparece em texto e o avatar do VLibras traduz para Libras. Até aqui, a pessoa escolhe com os dedos. O objetivo do projeto é que, no próximo passo, ela escolha sinalizando em Libras. É o classificador de sinais que estamos avaliando.

## Bloco 3. Os dados (1:30 a 2:15)

**Na tela:** terminal, na raiz do projeto, com o ambiente ativado.

```powershell
Clear-Host
Get-Content data_sintetico\manifest.jsonl -TotalCount 2
(Get-Content data_sintetico\manifest.jsonl).Count
```

O primeiro mostra duas amostras. O segundo deve mostrar **832**.

**Aponte com o cursor** para os campos `sign`, `signer_id` e `n_frames` da primeira linha.

**Fale:**

> Cada linha deste arquivo é uma amostra de um sinal. Tem o nome do sinal, quem sinalizou e o arquivo com as coordenadas da mão. São 832 amostras: 26 sinais, 4 sinalizadores e 8 repetições de cada. Atenção: esses 4 sinalizadores são fictícios. O dataset é sintético e serve para validar o método. A coleta com pessoas reais usa o comando totem-capture e o protocolo que deixamos documentado. Tudo isso fica fora do git, porque são arquivos grandes e podem ter dado pessoal.

## Bloco 4. Rodando os experimentos ao vivo (2:15 a 3:00)

**Na tela:** terminal.

```powershell
Clear-Host
totem-sweep --data-root data_sintetico --output-dir models\demo --knn-k 1,5,15 --rf-trees 10,50 --kmeans-k 26,104
```

Leva cerca de 30 segundos. O terminal mostra uma linha por configuração, com a acurácia.

**Fale enquanto roda:**

> Aqui eu rodo o comando totem-sweep. Ele treina e avalia o modelo várias vezes, mudando um parâmetro de cada vez. No K-NN, muda o K, que é quantos vizinhos votam. No Random Forest, muda o número de árvores. No K-Means, muda o número de clusters. A avaliação é sempre deixando uma pessoa inteira de fora do treino. Assim, o modelo é testado em alguém que ele nunca viu.

**Ao terminar,** aponte para a última linha: "Pronto: 7 configurações".

## Bloco 5. Resultado dos parâmetros (3:00 a 4:15)

**Na tela:** abra a figura da varredura completa (a que já estava pronta):

```powershell
Invoke-Item models\sweeps\20261116T034603Z_mean\comparacao.png
```

Se você refez a varredura completa, troque o nome da pasta pelo da sua.

**Aponte** para um gráfico por vez, da esquerda para a direita.

**Fale:**

> Este gráfico mostra a acurácia em cada configuração. No K-NN, com K igual a 1, a acurácia é 94,8%. Com K igual a 15, sobe para 97,8%, e o melhor ponto é K igual a 11, com 98,1%. Mais vizinhos votando deixam o modelo mais estável. No Random Forest, com 10 árvores a acurácia é 86,8%. Com 50 árvores, 92,7%. Com 200, chega a 96,9%. Com 500 não melhora: continua em 96,9%, mas demora mais que o dobro, 21,6 segundos contra 8,5. Por isso, 200 árvores é o ponto de equilíbrio. No K-Means, com 26 clusters, que é o número de sinais, a acurácia é 77,3%. Com 104 clusters, sobe para 90,1%. Mas isso não significa que o K-Means seja bom. Com 104 clusters, ele tem espaço para decorar cada sinal de cada pessoa. O K-Means não sabe o nome dos sinais, e nós damos o nome pelo voto das amostras de treino. Ele é uma referência, não é o nosso classificador.

## Bloco 6. Matriz de confusão e viés (4:15 a 5:00)

**Na tela:** abra a matriz e a figura de viés:

```powershell
Invoke-Item models\sweeps\20261116T034603Z_mean\matrizes_melhores.png
Invoke-Item models\sweeps\20261116T034603Z_mean\vies_por_sinalizador.png
```

**Fale:**

> Esta é a matriz de confusão das melhores configurações. Cada linha é o sinal verdadeiro e cada coluna é o que o modelo previu. O que importa é fora da diagonal, onde estão os erros. No K-NN com K igual a 1, o erro mais comum é "praia" previsto como "orla", 13 vezes. Com K igual a 11, cai para 6. No Random Forest com 200 árvores, o erro mais comum é "onde" confundido com "como chegar", 7 vezes, e o contrário, 5 vezes. Como os dados são sintéticos, esses pares parecidos foram criados de propósito. Os erros mostram isso, e não a semelhança entre sinais reais de Libras. Esta outra figura mostra a acurácia de cada pessoa quando ela fica de fora do treino. Com K-NN, com K igual a 11, a alice fica com 99,5% e o Diego com 96,2%, o mais baixo. O Diego foi simulado, de propósito, com gravação pior: mais ruído e iluminação fraca. A diferença entre o melhor e o pior sinalizador é de 3,4 pontos no K-NN e de 6,7 pontos no Random Forest com 200 árvores. Se um modelo vai bem com uns e mal com outros, isso é viés. Com só quatro sinalizadores, esse dado é indicativo, não prova. Com pessoas reais, a mesma análise poderia comparar por mão dominante, experiência em Libras e iluminação.

Se você não tiver certeza de uma afirmação, não improvise: abra o `summary.md` da pasta e leia a tabela "Pares mais confundidos". Os números que você diz precisam estar nele.

## Bloco 7. Limitações e próximos passos (5:00 a 5:30)

**Na tela:** volte ao README ou deixe o terminal limpo.

**Fale:**

> Resumindo: o método está pronto e testado. Já comparamos parâmetros de três modelos, com matriz de confusão e análise por pessoa. O limite é que os dados ainda são sintéticos. Os próximos passos são coletar com pessoas reais, ligar o classificador ao totem e validar com pessoas surdas ou intérpretes. Obrigado, professor.

---

## Se algo der errado na gravação

| Problema | O que fazer |
| --- | --- |
| A webcam não abre no `totem-menu` | Feche outros programas que usam a câmera. Tente `totem-menu --camera 1`. Se nada funcionar, grave só o site por toque e diga que o menu por dedos foi mostrado no check-in anterior. |
| O `totem-sweep` não é reconhecido | Rode `pip install -e .` com o ambiente ativado. |
| A varredura demora mais de 1 minuto | Use menos configurações, por exemplo `--knn-k 1,15 --rf-trees 10,50 --kmeans-k 26,104`, ou pule o ao vivo e comece direto pela figura. |
| As figuras não abrem | Elas ficam na pasta da varredura. Abra pelo Explorer. Se a pasta não tiver `.png`, instale com `pip install -r requirements.txt`. |
| Você errou uma fala | Pare, respire e repita a frase inteira. Corte depois. |

## Cola dos comandos

```powershell
.\.venv\Scripts\Activate.ps1
cd preview; python -m http.server 8080          # terminal A
totem-menu                                      # terminal B
Get-Content data_sintetico\manifest.jsonl -TotalCount 2
(Get-Content data_sintetico\manifest.jsonl).Count
totem-sweep --data-root data_sintetico --output-dir models\demo --knn-k 1,5,15 --rf-trees 10,50 --kmeans-k 26,104
Invoke-Item models\sweeps\20261116T034603Z_mean\comparacao.png
Invoke-Item models\sweeps\20261116T034603Z_mean\matrizes_melhores.png
Invoke-Item models\sweeps\20261116T034603Z_mean\vies_por_sinalizador.png
```
