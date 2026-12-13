"""Clients Gemini, partagés par l'agent déployé, le rejeu et Studio."""

from google import genai
from langchain_google_vertexai import ChatVertexAI

from agent_reclamation.config import Reglages
from agent_reclamation.gemini.analyseur import GeminiAnalyseur

DELAI_MODELE_SECONDES = 120


def analyseur(reglages: Reglages, modele: str) -> GeminiAnalyseur:
    client = genai.Client(vertexai=True, project=reglages.project_id, location=reglages.location)
    return GeminiAnalyseur(client, modele)


def modele_chat(reglages: Reglages, modele: str) -> ChatVertexAI:
    return ChatVertexAI(
        model_name=modele,
        project=reglages.project_id,
        location=reglages.location,
        temperature=0,
        max_retries=2,
        timeout=DELAI_MODELE_SECONDES,
    )
