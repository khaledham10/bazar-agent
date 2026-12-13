"""Firestore : `fiches/{commande}` et `fiches/{commande}/analyses/{message}`, supprimés 1 an après
leur dernière mise à jour."""

from datetime import UTC, datetime, timedelta

from google.cloud import firestore

from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.fiche import Fiche

FICHES = "fiches"
ANALYSES = "analyses"
CONSERVATION = timedelta(days=365)


class FichesFirestore:
    def __init__(self, client: firestore.Client) -> None:
        self._client = client
        self._fiches = client.collection(FICHES)

    def analyses(self, commande: str) -> list[Analyse]:
        documents = self._fiches.document(commande).collection(ANALYSES).stream()
        return [Analyse.model_validate(document.to_dict() or {}) for document in documents]

    def enregistrer(self, commande: str, fiche: Fiche, analyses: list[Analyse]) -> None:
        maintenant = datetime.now(UTC)
        dates = {"mise_a_jour": maintenant, "expire_at": maintenant + CONSERVATION}
        batch = self._client.batch()
        document = self._fiches.document(commande)
        batch.set(document, {**fiche.model_dump(mode="json"), **dates})
        for analyse in analyses:
            reference = document.collection(ANALYSES).document(analyse.message_id)
            batch.set(reference, {**analyse.model_dump(mode="json"), **dates})
        batch.commit()
