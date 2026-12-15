"""Analyse d'un message par Gemini (Vertex AI) : le média est lu par Gemini via son lien `gs://`."""

import asyncio
import json
import logging

from google import genai
from google.genai import errors, types
from langsmith import traceable

from agent_reclamation.consignes.analyse import ANALYSE, PAR_TYPE
from agent_reclamation.consignes.contexte import CONTEXTE
from agent_reclamation.llm.cout import cout_usd
from agent_reclamation.modeles.analyse import Analyse, AnalyseModele
from agent_reclamation.modeles.reclamation import Message
from agent_reclamation.modeles.valeurs import TypeMessage
from agent_reclamation.ports import AnalyseCoutee

logger = logging.getLogger(__name__)

ILLISIBLE = AnalyseModele(lisible=False, langue=None, compris="Fichier illisible ou refusé.")
DELAI_APPEL_MS = 120_000
QUOTA_DEPASSE = 429
ATTENTES_QUOTA_S = (5, 15, 30)


class GeminiAnalyseur:
    def __init__(self, client: genai.Client, modele: str) -> None:
        self._client = client
        self._modele = modele

    @traceable(run_type="llm", name="gemini_analyse")
    async def analyser(self, message: Message, question: str | None = None) -> AnalyseCoutee:
        """Tracé dans LangSmith à la main : google-genai n'est pas un modèle LangChain."""
        try:
            reponse = await self._appeler(message, question)
        except errors.ClientError as error:
            # 4xx : le fichier lui-même est refusé (vide, corrompu, format) ; réessayer n'y
            # changerait rien. Les 5xx et délais remontent : la réclamation sera reprise.
            logger.warning("média refusé par Gemini (%s) : %s", message.id, error)
            return AnalyseCoutee(analyse(message, ILLISIBLE, self._modele), 0.0)
        modele_lu = AnalyseModele.model_validate(json.loads(reponse.text))
        return AnalyseCoutee(
            analyse(message, modele_lu, self._modele), self._cout(reponse), jetons(reponse)
        )

    async def _appeler(
        self, message: Message, question: str | None
    ) -> types.GenerateContentResponse:
        """Un 429 (quota momentanément dépassé) n'est pas un fichier refusé : on réessaie, puis
        on laisse remonter l'erreur pour que la réclamation soit reprise au passage suivant."""
        for attente in (*ATTENTES_QUOTA_S, None):
            try:
                return await self._client.aio.models.generate_content(
                    model=self._modele,
                    contents=[types.Content(role="user", parts=contenu(message, question))],
                    config=self._config(message),
                )
            except errors.ClientError as error:
                if error.code != QUOTA_DEPASSE:
                    raise
                if attente is None:
                    raise RuntimeError(f"quota Gemini dépassé ({message.id})") from error
                logger.warning(
                    "quota Gemini dépassé (%s), nouvel essai dans %s s", message.id, attente
                )
                await asyncio.sleep(attente)
        raise AssertionError("inatteignable")

    def _config(self, message: Message) -> types.GenerateContentConfig:
        video = message.type == TypeMessage.VIDEO
        return types.GenerateContentConfig(
            system_instruction=CONTEXTE,
            temperature=0,
            response_mime_type="application/json",
            response_schema=AnalyseModele,
            # Vidéo : la basse résolution divise le coût par ~4 et suffit à voir un dommage.
            media_resolution=(types.MediaResolution.MEDIA_RESOLUTION_LOW if video else None),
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


def jetons(reponse: types.GenerateContentResponse) -> int:
    usage = reponse.usage_metadata
    if usage is None:
        return 0
    return (
        (usage.prompt_token_count or 0)
        + (usage.candidates_token_count or 0)
        + (usage.thoughts_token_count or 0)
    )


def contenu(message: Message, question: str | None) -> list[types.Part]:
    parties = [types.Part.from_text(text=f"{PAR_TYPE[message.type]}\n{ANALYSE}")]
    if question:
        parties.append(types.Part.from_text(text=f"Question précise : {question}"))
    if message.texte:
        parties.append(types.Part.from_text(text=f"Texte du client : {message.texte}"))
    if message.media:
        media = message.media
        parties.append(types.Part.from_uri(file_uri=media.gcs_uri, mime_type=media.mime_type))
    return parties


def analyse(message: Message, lu: AnalyseModele, modele: str) -> Analyse:
    media = message.media
    return Analyse(
        **lu.model_dump(),
        message_id=message.id,
        type=message.type,
        envoye_a=message.envoye_a,
        gcs_uri=media.gcs_uri if media else None,
        mime_type=media.mime_type if media else None,
        modele=modele,
    )
