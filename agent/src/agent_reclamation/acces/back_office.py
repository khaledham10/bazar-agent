"""Back-office `bazar-ecom` (HTTP) : lire une commande, la rembourser ou l'annuler.

Aucun nouvel essai automatique sur une action : si la réponse se perd, l'action a peut-être eu
lieu, et la refaire pourrait rembourser deux fois.
"""

from decimal import Decimal

import httpx

from agent_reclamation.modeles.commande import Action, Commande
from agent_reclamation.traitements.paiement.ports import ActionRefusee
from agent_reclamation.typage import JsonObject


class BackOfficeHttp:
    def __init__(self, client: httpx.Client, url: str) -> None:
        self._client = client
        self._url = url.rstrip("/")

    def commande(self, numero: str) -> Commande | None:
        reponse = self._client.get(f"{self._url}/orders/{numero}")
        if reponse.status_code == httpx.codes.NOT_FOUND:
            return None
        reponse.raise_for_status()
        return Commande.model_validate(reponse.json())

    def rembourser(self, numero: str, montant: Decimal, motif: str) -> Action:
        """Le montant part en texte (« 23.00 ») pour rester exact."""
        return self._agir(numero, "refunds", {"amount": f"{montant:.2f}", "reason": motif})

    def annuler(self, numero: str, motif: str) -> Action:
        """Annule une commande non expédiée ; le back-office rembourse tout ce qui reste payé."""
        return self._agir(numero, "cancellation", {"reason": motif})

    def _agir(self, numero: str, action: str, corps: JsonObject) -> Action:
        reponse = self._client.post(f"{self._url}/orders/{numero}/{action}", json=corps)
        if reponse.status_code == httpx.codes.CONFLICT:
            raise ActionRefusee(reponse.json()["detail"])
        reponse.raise_for_status()
        return Action.model_validate(reponse.json())
