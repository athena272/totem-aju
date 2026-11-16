# Protocolo de coleta com sinalizadores reais

O dataset de desenvolvimento (`alice`, `bruno`, `carla`, `diego`) é **sintético**:
valida o método (LOSO, métricas, relatórios), mas não diz nada sobre o
reconhecimento de Libras nem sobre viés. Para a análise de viés do relatório
final, precisamos de amostras gravadas por pessoas reais com `totem-capture`.

Este documento é o passo a passo de uma sessão de gravação. As regras gerais de
coleta estão em [`vocabulario-sinais.md`](vocabulario-sinais.md#regras-de-coleta).

## Meta mínima para o relatório final

| Item | Mínimo | Ideal |
| --- | --- | --- |
| Sinalizadores | 3 (o LOSO precisa de 2; com 3 já dá para comparar) | os 5 integrantes + colaboradores |
| Sinais | os 26 do vocabulário | os 26 |
| Repetições por sinal e pessoa | 5 | 20 (`MIN_REPETITIONS_PER_SIGN`) |
| Condições por pessoa | 1 | 2 (ex.: luz boa e luz fraca) |

Com 3 pessoas × 26 sinais × 5 repetições são 390 amostras, cerca de 30 minutos
de gravação por pessoa (2,5 s por amostra mais as pausas).

Se faltar tempo, é melhor **mais pessoas com menos repetições** do que poucas
pessoas com muitas: o viés aparece entre pessoas, não entre repetições.

## Antes de gravar

1. Ambiente completo (Python 3.12, `requirements.txt`) e `python scripts/smoke_mediapipe.py` passando.
2. Consentimento: a pessoa sabe que só as **coordenadas** dos landmarks são
   gravadas (nenhuma imagem ou vídeo), para que servem e que pode pedir a
   remoção. Ver [`terminologia-e-etica.md`](terminologia-e-etica.md).
3. Conferir a execução de cada sinal no Dicionário do INES. Sinal executado de
   forma diferente entre as pessoas vira "viés" falso no relatório.
4. Escolher o identificador da pessoa (`--signer`): minúsculo, sem acento,
   **o mesmo em todas as sessões** (ex.: `manoel`, `breno`).

## Durante a gravação

Para cada sinal (a lista sai com `totem-capture --list-signs`):

```powershell
totem-capture --sign banheiro --signer manoel --repetitions 5
```

- Cabeça e tronco no quadro, mãos com folga nas bordas.
- Cada repetição vai do repouso ao repouso.
- Se o CLI avisar **baixa taxa de detecção**, ajuste o enquadramento ou a luz e
  grave de novo.
- Anote a condição da sessão (local, luz, câmera) para o `signers.csv`.

## Atributos dos sinalizadores (`data/signers.csv`)

Para o relatório de viés agrupar os resultados, crie `data/signers.csv` (fica
fora do git junto com `data/`). Só `signer_id` é obrigatório; as outras colunas
são livres. Sugestão:

```csv
signer_id,mao_dominante,experiencia_libras,iluminacao
manoel,direita,aprendiz,boa
breno,esquerda,aprendiz,fraca
```

- `mao_dominante`: direita / esquerda. O MediaPipe distingue as mãos, e quem
  sinaliza com a esquerda inverte o vetor.
- `experiencia_libras`: surdo / intérprete / aprendiz. É a variável mais
  importante para o artigo: o totem é para pessoas surdas.
- `iluminacao` (ou `local`, `camera`): condição da gravação.

Registre só atributos que a pessoa aceitou informar. Atributos sensíveis (como
tom de pele, que afeta a detecção de mãos) só com consentimento explícito e,
no relatório, sempre agregados.

## Depois de gravar

```powershell
totem-sweep                       # compara K, árvores e clusters em data/
totem-train --model knn --knn-k 7 # gera o model.joblib da configuração escolhida
```

O `summary.md` da varredura traz a seção **Desempenho por sinalizador (viés)**
e, se o `signers.csv` existir, a tabela **Por atributo do sinalizador**. Com
poucas pessoas por grupo, esses números são descritivos: mostram onde olhar,
não provam diferença. Escreva isso no relatório.
