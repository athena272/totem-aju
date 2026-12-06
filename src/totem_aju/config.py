"""Constantes de configuracao do pipeline de visao e de coleta.

Centralizadas aqui para que coleta, treino e inferencia compartilhem
exatamente os mesmos valores. Divergencia entre esses numeros na coleta e na
inferencia e uma fonte silenciosa de queda de acuracia.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

# --- Topologia dos landmarks do MediaPipe Holistic ---------------------------

#: Quantidade de landmarks por mao no modelo de maos do MediaPipe.
HAND_LANDMARK_COUNT: Final[int] = 21

#: Quantidade de landmarks do modelo de pose do MediaPipe.
POSE_LANDMARK_COUNT: Final[int] = 33

#: Coordenadas por landmark (x, y, z).
COORDS_PER_LANDMARK: Final[int] = 3

#: Indice do pulso na mao. Usado como origem na normalizacao por translacao.
WRIST_INDEX: Final[int] = 0

#: Indice da base do dedo medio. Junto com o pulso, define a escala da mao.
MIDDLE_FINGER_MCP_INDEX: Final[int] = 9

# --- Janela temporal --------------------------------------------------------

#: Numero de quadros de uma amostra apos reamostragem. Todo tensor entregue ao
#: classificador tem exatamente este comprimento no eixo temporal.
SEQUENCE_LENGTH: Final[int] = 32

#: Duracao alvo da captura de uma repeticao, em segundos.
CAPTURE_DURATION_SECONDS: Final[float] = 2.5

# --- Camera -----------------------------------------------------------------

DEFAULT_CAMERA_INDEX: Final[int] = 0
DEFAULT_CAMERA_FPS: Final[int] = 30

# --- Persistencia -----------------------------------------------------------

#: Raiz dos dados de coleta. Ignorada pelo git (ver .gitignore).
DEFAULT_DATA_ROOT: Final[Path] = Path("data")

#: Nome do arquivo de indice das amostras, em formato JSON Lines.
MANIFEST_FILENAME: Final[str] = "manifest.jsonl"

#: Subdiretorio onde ficam os arrays de landmarks.
SAMPLES_DIRNAME: Final[str] = "samples"

#: Raiz dos artefatos de treino (modelos, metricas). Ignorada pelo git.
DEFAULT_MODELS_ROOT: Final[Path] = Path("models")

#: Nomes de extracao de features aceitos pelo totem-train.
FEATURE_MEAN: Final[str] = "mean"
FEATURE_FLATTEN: Final[str] = "flatten"
FEATURE_MODES: Final[tuple[str, ...]] = (FEATURE_MEAN, FEATURE_FLATTEN)

#: Nomes de modelos baseline aceitos pelo totem-train.
MODEL_KNN: Final[str] = "knn"
MODEL_RANDOM_FOREST: Final[str] = "random_forest"
MODEL_KMEANS: Final[str] = "kmeans"
MODEL_ALL: Final[str] = "all"
MODEL_CHOICES: Final[tuple[str, ...]] = (
    MODEL_KNN,
    MODEL_RANDOM_FOREST,
    MODEL_KMEANS,
    MODEL_ALL,
)

#: Semente padrao para reproducibilidade do treino.
DEFAULT_TRAIN_SEED: Final[int] = 42

#: Hiperparametros padrao dos modelos (os mesmos do baseline do Check-in 3).
DEFAULT_KNN_NEIGHBORS: Final[int] = 5
DEFAULT_RF_TREES: Final[int] = 200

#: Grades padrao do totem-sweep. O K-Means usa o numero de clusters; quando o
#: valor e omitido, usa um cluster por sinal presente no dataset.
DEFAULT_SWEEP_KNN_NEIGHBORS: Final[tuple[int, ...]] = (1, 3, 5, 7, 11, 15)
DEFAULT_SWEEP_RF_TREES: Final[tuple[int, ...]] = (10, 50, 100, 200, 500)
DEFAULT_SWEEP_KMEANS_CLUSTERS: Final[tuple[int, ...]] = (26, 52, 104)

#: Arquivo opcional com atributos dos sinalizadores, para a analise de vies.
SIGNERS_FILENAME: Final[str] = "signers.csv"

# --- Numero minimo de repeticoes recomendado por sinal e sinalizador --------

MIN_REPETITIONS_PER_SIGN: Final[int] = 20

# --- Menu por dedos ---------------------------------------------------------

#: Diretorio servido pelo preview. O estado dos gestos e gravado nele para que
#: o site o leia pelo mesmo servidor local.
PREVIEW_DIR: Final[Path] = Path("preview")

#: Arquivo com o estado da camera de gestos, lido pelo preview por polling.
GESTURE_STATE_FILENAME: Final[str] = "gesture_state.json"

#: Tempo que a contagem de dedos precisa ficar parada para virar uma escolha.
MENU_HOLD_SECONDS: Final[float] = 1.0

#: Tempo sem mao no quadro para liberar a repeticao do mesmo numero. Curto o
#: bastante para ser natural, longo o bastante para ignorar falhas de deteccao
#: de um ou dois quadros.
MENU_RELEASE_SECONDS: Final[float] = 0.4

#: Intervalo minimo entre gravacoes do estado, para nao escrever a cada quadro.
GESTURE_STATE_MIN_INTERVAL_SECONDS: Final[float] = 0.15

#: Maior contagem de dedos aceita pelo menu (uma mao).
MAX_FINGER_COUNT: Final[int] = 5


# Suavização temporal e heurísticas de visão
ALPHA_SUAVIZACAO_LANDMARKS: float = 0.5
LIMIAR_ANGULO_DEDO_ABERTO: float = 140.0
LIMIAR_ANGULO_POLEGAR_ABERTO: float = 150.0
