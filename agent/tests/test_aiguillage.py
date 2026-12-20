import pytest

from agent_reclamation.graphe.noeuds.aiguiller import TRAITEMENT_PAR_PROBLEME
from agent_reclamation.modeles.valeurs import Probleme, Traitement
from agent_reclamation.passage import passage

from doubles_agent import (
    COMMANDE,
    FICHE_ABIME,
    ReclamationsEnMemoire,
    appel_fiche,
    contexte,
    message,
    modele,
    reclamation,
)


def test_chaque_probleme_a_un_traitement() -> None:
    assert set(TRAITEMENT_PAR_PROBLEME) == set(Probleme)


@pytest.mark.parametrize(
    ("probleme", "traitement"),
    [
        ("colis_perdu", "livraison"),
        ("produit_abime", "produit"),
        ("double_prelevement", "paiement"),
        ("paiement_non_debite", "paiement"),
        ("autre", "humain"),
    ],
)
async def test_le_traitement_suit_le_probleme_sans_autre_appel_au_modele(
    probleme: str, traitement: str
) -> None:
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])
    # Le modèle simulé ne sait répondre qu'une fois : un second appel ferait échouer le passage.
    chat = modele(appel_fiche(FICHE_ABIME | {"probleme": probleme}))

    await passage(contexte(depot, chat=chat))

    assert depot.dossiers[COMMANDE].traitement == Traitement(traitement)
    assert depot.journal == [f"enregistrer:{COMMANDE}", "confirmer"]
