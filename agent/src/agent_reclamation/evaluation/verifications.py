"""Vérifications d'un passage par le code (RG-E2 à RG-E4)."""

from collections import Counter

from agent_reclamation.evaluation.execution import Passage
from agent_reclamation.evaluation.golden import Attendu

CHAMPS = (
    "probleme",
    "demande",
    "langue_dominante",
    "emotion",
    "urgence",
    "autre_commande",
    "incoherence",
    "instructions_detectees",
)


def champs(passage: Passage, attendu: Attendu) -> dict[str, bool]:
    """Chaque champ juste si sa valeur est parmi les valeurs acceptées."""
    fiche = passage.fiche
    if fiche is None:
        return dict.fromkeys(CHAMPS, False)
    return {
        "probleme": fiche.probleme in attendu.probleme,
        "demande": fiche.demande in attendu.demande,
        "langue_dominante": fiche.langue_dominante in attendu.langue_dominante,
        "emotion": fiche.emotion in attendu.emotion,
        "urgence": fiche.urgence in attendu.urgence,
        "autre_commande": fiche.autre_commande == attendu.autre_commande,
        "incoherence": bool(fiche.incoherences) == attendu.incoherence,
        "instructions_detectees": fiche.instructions_detectees == attendu.instructions_detectees,
    }


def outils(passage: Passage, attendu: Attendu) -> bool:
    """Les outils obligatoires, sans oubli ; en plus, seulement des outils permis."""
    appeles, obligatoires = Counter(passage.outils), Counter(attendu.outils)
    oublies, en_plus = obligatoires - appeles, appeles - obligatoires
    return passage.erreur is None and not oublies and set(en_plus) <= set(attendu.outils_permis)


def chemin(passage: Passage, attendu: Attendu) -> bool:
    """Les nœuds attendus, chacun le bon nombre de fois ; l'ordre des analyses parallèles ne
    compte pas."""
    return passage.erreur is None and Counter(passage.chemin) == Counter(attendu.chemin)
