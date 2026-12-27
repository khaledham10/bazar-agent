"""Firestore : `fiches/{numéro de commande}` (dossier et toutes ses analyses), supprimé 1 an
après sa dernière mise à jour."""

from datetime import UTC, datetime, timedelta

from google.cloud import firestore

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.dossier import Dossier
from agent_reclamation.traitements.paiement.modeles import IssuePaiement

FICHES = "fiches"
CONSERVATION = timedelta(days=365)


class DossiersFirestore:
    def __init__(self, client: firestore.Client) -> None:
        self._dossiers = client.collection(FICHES)

    def analyses(self, numero_commande: str) -> list[Analyse]:
        """Analyses déjà faites : celles du dossier, pour ne pas réanalyser un message."""
        document = self._dossiers.document(numero_commande).get(field_paths=["analyses"])
        donnees = document.to_dict() or {}
        return [Analyse.model_validate(a) for a in donnees.get("analyses", [])]

    def enregistrer(self, dossier: Dossier) -> None:
        maintenant = datetime.now(UTC)
        self._dossiers.document(dossier.numero_commande).set(
            {
                **dossier.model_dump(mode="json"),
                "mise_a_jour": maintenant,
                "expire_at": maintenant + CONSERVATION,
            }
        )

    def enregistrer_decision(self, numero_commande: str, issue: IssuePaiement) -> None:
        """Après la décision du conseiller : seul le paiement du dossier change."""
        self._dossiers.document(numero_commande).update(
            {"paiement": issue.model_dump(mode="json"), "mise_a_jour": datetime.now(UTC)}
        )
