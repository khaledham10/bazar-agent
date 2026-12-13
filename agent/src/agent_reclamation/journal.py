"""Logs JSON (lus par Cloud Logging), avec les identifiants du traitement sur chaque ligne.

`passage_id` : un passage (un appel à l'agent). `traitement_id` : un traitement d'une
réclamation (une même commande est retraitée à chaque nouveau message). `commande` : la
réclamation.
Portés par des `contextvars` : les tâches asyncio et les threads (`to_thread`) en héritent.
"""

import json
import logging
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

IDENTIFIANTS: dict[str, ContextVar[str | None]] = {
    nom: ContextVar(nom, default=None) for nom in ("passage_id", "traitement_id", "commande")
}


class FormatJson(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ligne = {
            "severity": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            **{nom: valeur for nom, var in IDENTIFIANTS.items() if (valeur := var.get())},
            **getattr(record, "details", {}),
        }
        if record.exc_info:
            ligne["exception"] = self.formatException(record.exc_info)
        return json.dumps(ligne, ensure_ascii=False, default=str)


def configurer(niveau: int = logging.INFO) -> None:
    sortie = logging.StreamHandler(sys.stdout)
    sortie.setFormatter(FormatJson())
    logging.basicConfig(level=niveau, handlers=[sortie], force=True)


@contextmanager
def identifiants(**valeurs: str) -> Iterator[None]:
    """Ajoute des identifiants à toutes les lignes écrites dans ce bloc."""
    jetons = [(IDENTIFIANTS[nom], IDENTIFIANTS[nom].set(valeur)) for nom, valeur in valeurs.items()]
    try:
        yield
    finally:
        for var, jeton in reversed(jetons):
            var.reset(jeton)


def nouvel_id() -> str:
    return uuid.uuid4().hex[:12]


def info(logger: logging.Logger, message: str, **details: object) -> None:
    """Une ligne avec des champs en plus (`statut`, `cout_usd`…), filtrables dans Cloud Logging."""
    logger.info(message, extra={"details": details})
