import os
from datetime import date

import pytest
from mcp import types

from agent_reclamation.acces.politique_mcp import PolitiqueMcp, RechercheImpossible, lire_passages

PASSAGE = {
    "identifiant": "REM-4@cgv-remboursements-v1",
    "contexte": "Remboursements et avoirs",
    "texte": "Nous émettons le remboursement sous 5 jours ouvrés.",
    "chemin": "public/cgv/remboursements-v1.html",
    "page": None,
    "visibilite": "publique",
    "priorite": 1,
    "valide_du": "2026-01-01",
    "valide_au": "2026-10-31",
    "score": 0.7,
}


def test_les_passages_rendus_par_le_serveur_sont_types() -> None:
    resultat = types.CallToolResult(content=[], structured_content={"result": [PASSAGE]})

    (passage,) = lire_passages(resultat)

    assert passage.identifiant == "REM-4@cgv-remboursements-v1"
    assert passage.valide_au == date(2026, 10, 31)


def test_une_erreur_du_serveur_est_une_panne_avec_son_message() -> None:
    erreur = types.TextContent(type="text", text="date_commande invalide")
    resultat = types.CallToolResult(content=[erreur], is_error=True)

    with pytest.raises(RechercheImpossible, match="date_commande invalide"):
        lire_passages(resultat)


@pytest.mark.skipif(
    "AGENT_CONNAISSANCES_URL" not in os.environ,
    reason="appel réel : AGENT_CONNAISSANCES_URL=https://…/mcp et un compte autorisé",
)
async def test_le_vrai_serveur_rend_les_regles_en_vigueur_a_la_date_de_la_commande() -> None:
    politique = PolitiqueMcp(os.environ["AGENT_CONNAISSANCES_URL"])

    passages = await politique.chercher("délai de remboursement", date(2026, 6, 4), 2)

    assert len(passages) == 2
    assert all(p.valide_du <= date(2026, 6, 4) for p in passages)
