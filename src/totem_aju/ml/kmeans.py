"""K-Means usado como classificador, para comparar com K-NN e Random Forest.

O K-Means e nao supervisionado: agrupa as amostras sem olhar o rotulo. Para
gerar uma matriz de confusao comparavel com a dos outros modelos, cada cluster
recebe o rotulo mais frequente entre as amostras de treino que cairam nele
(voto majoritario). No teste, a amostra recebe o rotulo do cluster mais
proximo.

O rotulo e usado so para *nomear* os clusters, nunca para forma-los. Por isso o
resultado mede o quanto os sinais ja se separam naturalmente no espaco das
features; e uma referencia, nao um concorrente justo dos modelos supervisionados.
"""

from __future__ import annotations

import warnings
from collections import Counter

import numpy as np
from numpy.typing import NDArray
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.cluster import KMeans

# No Windows, o joblib tenta contar os nucleos fisicos chamando um programa
# externo e, quando falha, avisa com "[WinError 2]" no meio do progresso. O
# aviso e inofensivo (ele usa os nucleos logicos); so este e silenciado.
warnings.filterwarnings(
    "ignore",
    message="Could not find the number of physical cores",
    category=UserWarning,
)


class KMeansMajorityClassifier(ClassifierMixin, BaseEstimator):
    """K-Means com rotulo por voto majoritario dentro de cada cluster.

    Args:
        n_clusters: numero de clusters. ``None`` usa um por classe do treino.
            E limitado ao numero de amostras de treino.
        random_state: semente do K-Means.
        n_init: inicializacoes do K-Means (fica a melhor).
    """

    def __init__(
        self,
        n_clusters: int | None = None,
        random_state: int | None = None,
        n_init: int = 10,
    ) -> None:
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.n_init = n_init

    def fit(
        self, x: NDArray[np.floating], y: NDArray[np.integer]
    ) -> KMeansMajorityClassifier:
        x = np.asarray(x)
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        wanted = self.n_clusters if self.n_clusters is not None else len(self.classes_)
        n_clusters = max(1, min(int(wanted), len(x)))
        self.kmeans_ = KMeans(
            n_clusters=n_clusters,
            n_init=self.n_init,
            random_state=self.random_state,
        )
        assignments = self.kmeans_.fit_predict(x)

        # Cluster sem amostra (raro, mas possivel) herda a classe mais comum.
        fallback = Counter(y.tolist()).most_common(1)[0][0]
        mapping = np.full(n_clusters, fallback, dtype=y.dtype)
        for cluster in range(n_clusters):
            members = y[assignments == cluster]
            if members.size:
                mapping[cluster] = Counter(members.tolist()).most_common(1)[0][0]
        self.cluster_labels_ = mapping
        return self

    def predict(self, x: NDArray[np.floating]) -> NDArray[np.integer]:
        clusters = self.kmeans_.predict(np.asarray(x))
        return self.cluster_labels_[clusters]
