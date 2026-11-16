"""Gera o dataset sintetico de desenvolvimento (alice, bruno, carla, diego).

**Nao e Libras**: serve para rodar ``totem-train`` e ``totem-sweep`` sem ter
gravado nada e validar o metodo (LOSO, metricas, relatorios). Grava em
``data_sintetico/``, separado de ``data/``, para nunca misturar com amostras
reais. Detalhes em ``totem_aju.data.synthetic``.

Uso::

    python scripts/gerar_dataset_sintetico.py
    totem-sweep --data-root data_sintetico
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from totem_aju.config import SIGNERS_FILENAME
from totem_aju.data.synthetic import generate_dataset, write_signers_csv

DEFAULT_ROOT = Path("data_sintetico")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--repetitions", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    try:
        total = generate_dataset(
            args.root, repetitions=args.repetitions, seed=args.seed
        )
    except (FileExistsError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    csv_path = write_signers_csv(args.root / SIGNERS_FILENAME)
    print(f"{total} amostras sinteticas em {args.root}")
    print(f"Atributos ficticios dos sinalizadores em {csv_path}")
    print(f"Proximo passo: totem-sweep --data-root {args.root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
