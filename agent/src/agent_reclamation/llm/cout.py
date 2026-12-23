"""Coût d'un appel Gemini, à partir des jetons consommés.

Tarifs Vertex AI publiés (USD par million de jetons, contexte ≤ 200 k), relevés le 13/12/2026 :
à revoir si Google les change. Les jetons de réflexion sont facturés comme la sortie.
"""

from dataclasses import dataclass

from langchain_core.messages import AIMessage


@dataclass(frozen=True)
class Tarif:
    entree: float
    entree_audio: float
    sortie: float


TARIFS_USD_PAR_MILLION = {
    "gemini-2.5-flash": Tarif(entree=0.30, entree_audio=1.00, sortie=2.50),
    "gemini-2.5-flash-lite": Tarif(entree=0.10, entree_audio=0.30, sortie=0.40),
    "gemini-2.5-pro": Tarif(entree=1.25, entree_audio=1.25, sortie=10.00),
}
EUR_PAR_USD = 0.86
"""Taux de conversion retenu pour le rapport (hypothèse, à mettre à jour)."""


def cout_usd(modele: str, entree: int, entree_audio: int, sortie: int) -> float:
    tarif = TARIFS_USD_PAR_MILLION.get(modele)
    if tarif is None:
        return 0.0
    hors_audio = max(entree - entree_audio, 0)
    total = hors_audio * tarif.entree + entree_audio * tarif.entree_audio + sortie * tarif.sortie
    return total / 1_000_000


def en_euros(usd: float) -> float:
    return usd * EUR_PAR_USD


def cout_message(message: AIMessage, nom_modele: str) -> float:
    usage = message.usage_metadata or {}
    return cout_usd(nom_modele, usage.get("input_tokens", 0), 0, usage.get("output_tokens", 0))
