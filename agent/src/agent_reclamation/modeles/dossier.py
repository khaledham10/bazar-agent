"""Dossier d'une réclamation : ce qui est enregistré, un par commande."""

from pydantic import BaseModel, Field

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.commande import StatutCommande
from agent_reclamation.modeles.fiche import Fiche
from agent_reclamation.modeles.valeurs import Traitement
from agent_reclamation.modeles.version import Version
from agent_reclamation.traitements.paiement.modeles import IssuePaiement


class Dossier(BaseModel):
    numero_commande: str
    client: str | None
    statut_commande: StatutCommande | None
    """Au moment du passage."""
    fiche: Fiche
    """Seule partie écrite par le modèle."""
    traitement: Traitement
    """Choisi par le code à partir du problème (nœud `aiguiller`), jamais par le modèle."""
    version: Version
    """Version de l'agent qui a rédigé la fiche."""
    analyses: list[Analyse] = Field(default_factory=list)
    """Toutes les analyses de la réclamation, dans l'ordre d'envoi."""
    paiement: IssuePaiement | None = None
    """Ce qu'a fait le traitement paiement ; vide pour les autres traitements."""
