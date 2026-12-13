"""Back-office `bazar-ecom` (HTTP, lecture seule) : client et statut d'une commande."""

import httpx

from agent_reclamation.modeles.commande import CommandeInfo, Livraison
from agent_reclamation.typage import JsonObject


class BackOfficeHttp:
    def __init__(self, client: httpx.Client, url: str) -> None:
        self._client = client
        self._url = url.rstrip("/")

    def commande(self, numero: str) -> CommandeInfo:
        reponse = self._client.get(f"{self._url}/orders/{numero}")
        if reponse.status_code == httpx.codes.NOT_FOUND:
            return CommandeInfo.introuvable(numero)
        reponse.raise_for_status()
        return resumer_commande(numero, reponse.json())


def resumer_commande(numero: str, commande: JsonObject) -> CommandeInfo:
    """Ce qu'il faut à la fiche, sans coordonnées personnelles (e-mail, téléphone, adresse)."""
    client = commande["customer"]
    return CommandeInfo(
        numero=numero,
        trouvee=True,
        client=f"{client['first_name']} {client['last_name']}",
        client_id=client["id"],
        statut=commande["status"],
        passee_le=commande["placed_at"],
        articles=[f"{ligne['quantity']} x {ligne['product_name']}" for ligne in commande["lines"]],
        livraisons=[
            Livraison(
                statut=livraison["status"],
                transporteur=livraison["carrier"],
                prevue_le=livraison.get("expected_at"),
                livree_le=livraison.get("delivered_at"),
            )
            for livraison in commande.get("shipments") or []
        ],
    )
