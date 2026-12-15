"""Clients Gemini (Vertex AI, europe-west1), partagés par l'API, le rejeu et Studio."""

from google import genai
from langchain_google_genai import ChatGoogleGenerativeAI

from agent_reclamation.config import Reglages
from agent_reclamation.llm.analyseur import GeminiAnalyseur

DELAI_MODELE_SECONDES = 120


def analyseur(reglages: Reglages, modele: str) -> GeminiAnalyseur:
    client = genai.Client(vertexai=True, project=reglages.project_id, location=reglages.location)
    return GeminiAnalyseur(client, modele)


def modele_chat(
    reglages: Reglages, modele: str, location: str | None = None
) -> ChatGoogleGenerativeAI:
    """Modèle de l'agent qui rédige la fiche (remplace `ChatVertexAI`, déprécié). `location` :
    pour un modèle absent de la région de l'agent (préversions servies seulement en `global`)."""
    return ChatGoogleGenerativeAI(
        model=modele,
        vertexai=True,
        project=reglages.project_id,
        location=location or reglages.location,
        temperature=0,
        max_retries=2,
        timeout=DELAI_MODELE_SECONDES,
    )
