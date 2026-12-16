"""Back-office `bazar-ecom` (HTTP, lecture seule) : toute la commande, sans coordonnées."""

import httpx

from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.typage import JsonObject

CHAMPS_CLIENT_TRANSMIS = ("id", "first_name", "last_name")
"""Liste blanche : un champ personnel ajouté plus tard au back-office ne passe pas."""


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
    """Toute la commande ; du client, seuls l'identifiant et le nom (ni e-mail, ni téléphone,
    ni adresse)."""
    client = {k: v for k, v in commande["customer"].items() if k in CHAMPS_CLIENT_TRANSMIS}
    return CommandeInfo(
        numero=numero,
        trouvee=True,
        client=f"{client['first_name']} {client['last_name']}",
        client_id=client["id"],
        statut=commande["status"],
        commande=commande | {"customer": client},
    )
