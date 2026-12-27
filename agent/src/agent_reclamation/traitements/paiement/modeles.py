"""Modèles de l'agent paiement : les issues d'un remboursement ou d'une annulation, ce qui
attend un conseiller et la réponse du modèle. Les modèles partagés (commande, politique) sont
dans `modeles/`."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


@dataclass(frozen=True)
class Rembourse:
    montant: Decimal


@dataclass(frozen=True)
class AValider:
    """Écart au-dessus du plafond : rien n'est remboursé tant qu'un conseiller n'a pas validé."""

    montant: Decimal


@dataclass(frozen=True)
class EcartChange:
    """L'écart n'est plus celui que le conseiller a validé : rien n'est remboursé (RG-P12)."""

    ecart: Decimal


@dataclass(frozen=True)
class AucunEcart:
    ecart: Decimal
    """Nul ou négatif : le client n'a rien payé en trop."""


type Decision = Rembourse | AValider | AucunEcart


@dataclass(frozen=True)
class AnnulationPossible:
    montant_rembourse: Decimal


@dataclass(frozen=True)
class AnnulationImpossible:
    raison: str


type Verdict = AnnulationPossible | AnnulationImpossible


class TypeDemande(StrEnum):
    REMBOURSEMENT = "remboursement"
    """Écart au-dessus du plafond d'autonomie."""
    TRANSMISSION = "transmission"
    """Cas douteux ou hors politique (RG-P10)."""


@dataclass(frozen=True)
class Demande:
    """Ce que l'agent ne peut pas faire seul : un conseiller la voit et décide (RG-P11)."""

    type: TypeDemande
    numero_commande: str
    motif: str
    montant: Decimal | None = None


class ReponseAgent(BaseModel):
    """Ce que le modèle rend à la fin : le message au client et ce qu'il affirme, pour que le
    code le vérifie avant l'envoi (RG-P8)."""

    texte: str = Field(description="Le message au client, dans sa langue, sans passage interne.")
    montant_rembourse_annonce: Decimal | None = Field(
        ge=0,
        description="Le montant remboursé que le texte annonce, en euros. Vide s'il n'en annonce "
        "aucun.",
    )
    passages_utilises: list[str] = Field(
        description="Les identifiants des passages de politique sur lesquels la réponse "
        "s'appuie. Vide si aucun."
    )
    attend_le_client: bool = Field(
        description="Vrai si le texte demande une information au client (RG-P7)."
    )


class DecisionConseiller(BaseModel):
    """Ce que le conseiller répond à une demande en attente."""

    valide: bool
    commentaire: str = ""


class Remboursement(BaseModel):
    """Remboursement validé par un conseiller, gardé dans le dossier."""

    montant: Decimal
    rembourse_le: datetime
    commentaire: str
    """Celui du conseiller."""


class IssuePaiement(BaseModel):
    """Ce que le traitement paiement laisse dans le dossier."""

    message_client: str | None
    """Réponse de l'agent, ou message fixe si un conseiller doit décider (RG-P13)."""
    demandes: list[Demande] = Field(default_factory=list)
    """Ce qui attend un conseiller."""
    remboursement: Remboursement | None = None
    """Rempli quand un conseiller a validé un remboursement."""
