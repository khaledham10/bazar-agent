from types import SimpleNamespace
from typing import NoReturn

import pytest
from google.genai import errors

from agent_reclamation.llm import analyseur
from agent_reclamation.llm.analyseur import GeminiAnalyseur

from doubles_agent import message


def erreur(code: int) -> errors.ClientError:
    return errors.ClientError(code, {"error": {"code": code, "message": "x", "status": "x"}})


class ClientQuiRefuse:
    """Client Gemini dont chaque appel lève l'erreur donnée."""

    def __init__(self, code: int) -> None:
        self.appels = 0

        async def generate_content(**_: object) -> NoReturn:
            self.appels += 1
            raise erreur(code)

        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))


async def test_un_quota_depasse_est_reessaye_puis_remonte(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(analyseur, "ATTENTES_QUOTA_S", (0, 0))
    client = ClientQuiRefuse(429)

    with pytest.raises(RuntimeError, match="quota"):
        await GeminiAnalyseur(client, "gemini-2.5-flash").analyser(message("m1", "image", 1))

    assert client.appels == 3


async def test_un_fichier_refuse_devient_illisible_sans_nouvel_essai() -> None:
    client = ClientQuiRefuse(400)

    resultat = await GeminiAnalyseur(client, "gemini-2.5-flash").analyser(message("m1", "image", 1))

    assert resultat.analyse.lisible is False and client.appels == 1
