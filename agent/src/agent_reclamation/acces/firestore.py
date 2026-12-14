"""Firestore : `fiches/{commande}` (fiche et toutes ses analyses), supprimée 1 an après sa
dernière mise à jour."""

from datetime import UTC, datetime, timedelta

from google.cloud import firestore

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.fiche import Fiche

FICHES = "fiches"
CONSERVATION = timedelta(days=365)


class FichesFirestore:
    def __init__(self, client: firestore.Client) -> None:
        self._fiches = client.collection(FICHES)

    def analyses(self, commande: str) -> list[Analyse]:
        """Analyses déjà faites : celles de la fiche, pour ne pas réanalyser un message."""
        document = self._fiches.document(commande).get(field_paths=["analyses"])
        donnees = document.to_dict() or {}
        return [Analyse.model_validate(a) for a in donnees.get("analyses", [])]

    def enregistrer(self, fiche: Fiche) -> None:
        maintenant = datetime.now(UTC)
        self._fiches.document(fiche.commande).set(
            {
                **fiche.model_dump(mode="json"),
                "mise_a_jour": maintenant,
                "expire_at": maintenant + CONSERVATION,
            }
        )
