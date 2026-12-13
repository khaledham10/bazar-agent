"""Analyse d'un message par Gemini (Vertex AI) : le média est lu par Gemini via son lien `gs://`."""

import json
import logging
from typing import Any

from google import genai
from google.genai import errors, types

from agent_reclamation import consignes
from agent_reclamation.gemini.cout import cout_usd
from agent_reclamation.modeles import Analyse, AnalyseModele
from agent_reclamation.ports import AnalyseCoutee

logger = logging.getLogger(__name__)

JsonObject = dict[str, Any]

ILLISIBLE = AnalyseModele(lisible=False, langue=None, compris="Fichier illisible ou refusé.")
DELAI_APPEL_MS = 120_000


class GeminiAnalyseur:
    def __init__(self, client: genai.Client, modele: str) -> None:
        self._client = client
        self._modele = modele

    async def analyser(self, recu: JsonObject, question: str | None = None) -> AnalyseCoutee:
        try:
            reponse = await self._client.aio.models.generate_content(
                model=self._modele,
                contents=[types.Content(role="user", parts=contenu(recu, question))],
                config=self._config(recu),
            )
        except errors.ClientError as error:
            # 4xx : le fichier lui-même est refusé (vide, corrompu, format) ; réessayer n'y
            # changerait rien. Les 5xx et délais remontent : le paquet sera repris.
            logger.warning("média refusé par Gemini (%s) : %s", recu["id"], error)
            return AnalyseCoutee(analyse(recu, ILLISIBLE, self._modele), 0.0)
        modele_lu = AnalyseModele.model_validate(json.loads(reponse.text))
        return AnalyseCoutee(analyse(recu, modele_lu, self._modele), self._cout(reponse))

    def _config(self, recu: JsonObject) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=consignes.CONTEXTE,
            temperature=0,
            response_mime_type="application/json",
            response_schema=AnalyseModele,
            # Vidéo : la basse résolution divise le coût par ~4 et suffit à voir un dommage.
            media_resolution=(
                types.MediaResolution.MEDIA_RESOLUTION_LOW if recu["type"] == "video" else None
            ),
            http_options=types.HttpOptions(timeout=DELAI_APPEL_MS),
        )

    def _cout(self, reponse: types.GenerateContentResponse) -> float:
        usage = reponse.usage_metadata
        if usage is None:
            return 0.0
        audio = sum(
            detail.token_count or 0
            for detail in usage.prompt_tokens_details or []
            if detail.modality == types.MediaModality.AUDIO
        )
        sortie = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
        return cout_usd(self._modele, usage.prompt_token_count or 0, audio, sortie)


def contenu(recu: JsonObject, question: str | None) -> list[types.Part]:
    consigne = consignes.PAR_TYPE.get(recu["type"], consignes.PAR_TYPE["document"])
    parties = [types.Part.from_text(text=f"{consigne}\n{consignes.ANALYSE}")]
    if question:
        parties.append(types.Part.from_text(text=f"Question précise : {question}"))
    if recu.get("texte"):
        parties.append(types.Part.from_text(text=f"Texte du client : {recu['texte']}"))
    media = recu.get("media")
    if media:
        parties.append(types.Part.from_uri(file_uri=media["gcs_uri"], mime_type=media["mime_type"]))
    return parties


def analyse(recu: JsonObject, lu: AnalyseModele, modele: str) -> Analyse:
    media = recu.get("media") or {}
    return Analyse(
        **lu.model_dump(),
        message_id=recu["id"],
        type=recu["type"],
        envoye_a=recu["envoye_a"],
        gcs_uri=media.get("gcs_uri"),
        mime_type=media.get("mime_type"),
        modele=modele,
    )
