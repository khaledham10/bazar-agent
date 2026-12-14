import pytest

from agent_reclamation.graphe.aretes.router_analyses import router_analyses
from agent_reclamation.graphe.construction import construire_graphe
from agent_reclamation.graphe.noeuds.enregistrer import COMMANDE_INTROUVABLE
from agent_reclamation.graphe.noeuds.rediger_fiche import pour_lecture
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.bilan import Bilan, Statut
from agent_reclamation.modeles.commande import CommandeInfo
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.valeurs import TypeManque
from agent_reclamation.passage import passage

from doubles_agent import (
    COMMANDE,
    FICHE_ABIME,
    AnalyseurSimule,
    ReclamationsEnMemoire,
    appel_fiche,
    appel_outil,
    contexte,
    message,
    modele,
    reclamation,
)


async def test_aucun_message() -> None:
    depot = ReclamationsEnMemoire([])
    assert await passage(contexte(depot)) == Bilan()
    assert depot.fiches == {}


async def test_vocal_et_photo_donnent_une_fiche_puis_confirmation() -> None:
    depot = ReclamationsEnMemoire(
        [reclamation([message("vocal", "audio", 100), message("photo", "image", 200)])]
    )
    analyseur = AnalyseurSimule()

    bilan = await passage(contexte(depot, analyseur))

    fiche = depot.fiches[COMMANDE]
    assert fiche.probleme == "produit_abime"
    assert fiche.client == "Alex Munoz"
    assert fiche.nb_messages == 2
    assert sorted(a.message_id for a in depot.analyses[COMMANDE]) == ["photo", "vocal"]
    assert sorted(appel[0] for appel in analyseur.appels) == ["photo", "vocal"]
    assert depot.journal == [f"enregistrer:{COMMANDE}", "confirmer"]
    assert sorted(depot.confirmes) == ["ack-photo", "ack-vocal"]
    assert bilan.reclamations[0].statut == Statut.TRAITE
    assert bilan.reclamations[0].cout_usd > 0


async def test_message_deja_analyse_confirme_sans_reanalyse() -> None:
    deja = Analyse(
        message_id="m1",
        type="text",
        envoye_a=1,
        lisible=True,
        langue=None,
        compris="x",
        modele="x",
    )
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1, "ack-2")], [deja])])
    analyseur = AnalyseurSimule()

    bilan = await passage(contexte(depot, analyseur, chat=modele()))

    assert analyseur.appels == []
    assert depot.fiches == {}
    assert depot.confirmes == ["ack-2"]
    assert bilan.reclamations[0].statut == Statut.DOUBLON


async def test_panne_d_analyse_aucune_confirmation() -> None:
    depot = ReclamationsEnMemoire([reclamation([message("vocal", "audio", 100)])])

    bilan = await passage(contexte(depot, AnalyseurSimule(echoue_sur={"vocal"})))

    assert depot.confirmes == []
    assert depot.fiches == {}
    assert bilan.reclamations[0].statut == Statut.ECHEC


async def test_une_reclamation_en_echec_n_empeche_pas_les_autres() -> None:
    autre = reclamation([message("ok", "text", 1)], commande="BA-2026-000077")
    depot = ReclamationsEnMemoire([reclamation([message("ko", "audio", 1)]), autre])

    await passage(contexte(depot, AnalyseurSimule(echoue_sur={"ko"})))

    assert list(depot.fiches) == ["BA-2026-000077"]
    assert depot.confirmes == ["ack-ok"]


async def test_commande_introuvable_signalee_dans_les_manques() -> None:
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])], commandes={})

    await passage(contexte(depot))

    fiche = depot.fiches[COMMANDE]
    assert fiche.client is None
    assert fiche.manques == [COMMANDE_INTROUVABLE]


async def test_outil_lire_commande_puis_fiche() -> None:
    autre = CommandeInfo(numero="BA-2026-000077", trouvee=True, client="Alex Munoz")
    depot = ReclamationsEnMemoire([], commandes={"BA-2026-000077": autre})
    chat = modele(appel_outil("lire_commande", {"numero": "BA-2026-000077"}), appel_fiche())
    graphe = construire_graphe()
    entree = Entree(reclamation=reclamation([message("m1", "text", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(depot, chat=chat))

    assert depot.commandes_lues == [COMMANDE, "BA-2026-000077"]
    assert fin["fiche"].probleme == "produit_abime"
    assert fin["cout_usd"] > 0


CONTRADICTION = {
    "type": "contradiction",
    "detail": "La photo ne montre aucun dommage.",
    "message_id": "photo",
}


async def test_reanalyse_d_un_media_contradictoire() -> None:
    analyseur = AnalyseurSimule()
    chat = modele(
        appel_outil(
            "reanalyser_media", {"message_id": "photo", "question": "Le produit est-il cassé ?"}
        ),
        appel_fiche(FICHE_ABIME | {"manques": [CONTRADICTION]}),
    )
    depot = ReclamationsEnMemoire([])
    graphe = construire_graphe()
    entree = Entree(reclamation=reclamation([message("photo", "image", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(depot, analyseur, chat))

    assert analyseur.appels[-1] == ("photo", "Le produit est-il cassé ?")
    assert fin["fiche"].manques[0].type == TypeManque.CONTRADICTION
    assert fin["fiche"].manques[0].message_id == "photo"


async def test_trop_de_tours_echec_sans_confirmation() -> None:
    boucle = [appel_outil("lire_commande", {"numero": COMMANDE}, f"o{i}") for i in range(5)]
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])

    bilan = await passage(contexte(depot, chat=modele(*boucle), max_tours=3))

    assert bilan.reclamations[0].statut == Statut.ECHEC
    assert depot.confirmes == []


@pytest.mark.parametrize(
    ("type_", "noeud"),
    [
        ("text", "analyser_texte"),
        ("audio", "analyser_audio"),
        ("image", "analyser_image"),
        ("video", "analyser_video"),
        ("document", "analyser_document"),
    ],
)
def test_router_par_type(type_: str, noeud: str) -> None:
    envois = router_analyses({"reclamation": reclamation([message("m", type_, 1)])})
    assert [envoi.node for envoi in envois] == [noeud]


def test_le_modele_lit_l_emotion_de_chaque_message() -> None:
    analyse = Analyse(
        message_id="v",
        type="audio",
        envoye_a=0,
        lisible=True,
        langue=None,
        compris="x",
        emotion="en_colere",
        modele="x",
    )

    assert pour_lecture(analyse)["emotion"] == "en_colere"


async def test_entree_json_validee_et_typee() -> None:
    entree = {"reclamation": reclamation([message("m1", "text", 1)]).model_dump(mode="json")}

    fin = await construire_graphe().ainvoke(entree, context=contexte(ReclamationsEnMemoire([])))

    assert fin["reclamation"].commande == COMMANDE
    assert fin["fiche"].nb_messages == 1


async def test_le_passage_vide_la_file_lot_apres_lot() -> None:
    class DeuxLots(ReclamationsEnMemoire):
        def __init__(self) -> None:
            super().__init__([])
            self._lots = [
                [reclamation([message("m1", "text", 1)])],
                [reclamation([message("m2", "text", 2)], commande="BA-2026-000077")],
            ]

        async def en_attente(self):
            return self._lots.pop(0) if self._lots else []

    depot = DeuxLots()

    bilan = await passage(contexte(depot, chat=modele(appel_fiche(), appel_fiche())))

    assert [r.commande for r in bilan.reclamations] == [COMMANDE, "BA-2026-000077"]
    assert sorted(depot.confirmes) == ["ack-m1", "ack-m2"]


async def test_le_modele_ne_peut_pas_declarer_la_commande_introuvable() -> None:
    faux = {"type": "commande_introuvable", "detail": "Je ne la trouve pas."}
    chat = modele(appel_fiche(FICHE_ABIME | {"manques": [faux]}))
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])

    await passage(contexte(depot, chat=chat))

    assert depot.fiches[COMMANDE].manques == []
