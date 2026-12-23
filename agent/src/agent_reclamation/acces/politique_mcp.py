"""Politique de Bazar Atlas : l'outil MCP `chercher_politique` du service privé
`connaissances-serveur` (dépôt `bazar-connaissances`).

Le service est privé : chaque appel porte un jeton d'identité Google. Le droit d'appel du compte
`agent-reclamation` est donné par Terraform, dans `bazar-connaissances/infra/serveur.tf`.
"""

import asyncio
from datetime import date

import google.auth
import google.auth.transport.requests
import httpx2
from google.auth.exceptions import DefaultCredentialsError
from google.oauth2 import id_token
from mcp import ClientSession, types
from mcp.client.streamable_http import streamable_http_client
from pydantic import TypeAdapter

from agent_reclamation.modeles.politique import PassagePolitique

OUTIL = "chercher_politique"
DELAI_SECONDES = 30
PASSAGES = TypeAdapter(list[PassagePolitique])


class RechercheImpossible(Exception):
    """Le serveur a refusé ou raté la recherche : une panne, pas une réponse pour le modèle."""


class PolitiqueMcp:
    def __init__(self, url: str) -> None:
        self._url = url
        self._audience = url.removesuffix("/mcp")

    async def chercher(self, question: str, date_commande: date, k: int) -> list[PassagePolitique]:
        jeton = await asyncio.to_thread(obtenir_jeton_identite, self._audience)
        entetes = {"Authorization": f"Bearer {jeton}"}
        arguments = {"question": question, "date_commande": date_commande.isoformat(), "k": k}
        async with (
            httpx2.AsyncClient(headers=entetes, timeout=DELAI_SECONDES) as http,
            streamable_http_client(self._url, http_client=http) as (lecture, ecriture, *_),
            ClientSession(lecture, ecriture) as session,
        ):
            await session.initialize()
            resultat = await session.call_tool(OUTIL, arguments)
        return lire_passages(resultat)


def lire_passages(resultat: types.Result) -> list[PassagePolitique]:
    if not isinstance(resultat, types.CallToolResult):
        raise RechercheImpossible(f"Réponse inattendue du serveur : {type(resultat).__name__}")
    if resultat.is_error or resultat.structured_content is None:
        texte = " ".join(c.text for c in resultat.content if isinstance(c, types.TextContent))
        raise RechercheImpossible(texte or "Le serveur n'a rendu aucun passage.")
    return PASSAGES.validate_python(resultat.structured_content["result"])


def obtenir_jeton_identite(audience: str) -> str:
    """Compte de service (Cloud Run, Cloud Build) : jeton émis pour le service appelé.
    Compte personnel (poste local, ADC) : il ne peut pas en émettre ; son jeton d'identité,
    accepté par Cloud Run, est utilisé à la place."""
    requete = google.auth.transport.requests.Request()
    try:
        jeton = id_token.fetch_id_token(requete, audience)
    except DefaultCredentialsError:
        identifiants, _ = google.auth.default(scopes=["openid", "email"])
        identifiants.refresh(requete)
        jeton = getattr(identifiants, "id_token", None)
    if not jeton:
        raise RechercheImpossible("Aucun jeton d'identité : relancer l'authentification gcloud.")
    return jeton
