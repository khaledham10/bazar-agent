import pytest

from agent_reclamation.graphe.aretes.router_analyses import router_analyses
from agent_reclamation.graphe.construction import construire_graphe
from agent_reclamation.graphe.noeuds.rediger_fiche import preparer_lecture
from agent_reclamation.modeles.analyse import Analyse, pour_lecture
from agent_reclamation.modeles.bilan import Bilan, Statut
from agent_reclamation.modeles.commande import COMMANDE_INTROUVABLE
from agent_reclamation.modeles.etat import Entree
from agent_reclamation.modeles.reclamation import Reclamation
from agent_reclamation.passage import passage

from doubles_agent import (
    COMMANDE,
    FICHE_ABIME,
    VERSION,
    AnalyseurSimule,
    ReclamationsEnMemoire,
    appel_fiche,
    appel_outil,
    contexte,
    message,
    modele,
    reclamation,
)
from doubles_commande import commande


async def test_aucun_message() -> None:
    depot = ReclamationsEnMemoire([])
    assert await passage(contexte(depot)) == Bilan()
    assert depot.dossiers == {}


async def test_vocal_et_photo_donnent_une_fiche_puis_confirmation() -> None:
    depot = ReclamationsEnMemoire(
        [reclamation([message("vocal", "audio", 100), message("photo", "image", 200)])]
    )
    analyseur = AnalyseurSimule()

    bilan = await passage(contexte(depot, analyseur))

    dossier = depot.dossiers[COMMANDE]
    assert dossier.fiche.probleme == "produit_abime"
    assert dossier.traitement == "produit"
    assert dossier.client == "Alex Munoz"
    assert dossier.statut_commande == "delivered"
    assert [a.message_id for a in dossier.analyses] == ["vocal", "photo"]
    assert dossier.version == VERSION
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
    assert depot.dossiers == {}
    assert depot.confirmes == ["ack-2"]
    assert bilan.reclamations[0].statut == Statut.DOUBLON


async def test_panne_d_analyse_aucune_confirmation() -> None:
    depot = ReclamationsEnMemoire([reclamation([message("vocal", "audio", 100)])])

    bilan = await passage(contexte(depot, AnalyseurSimule(echoue_sur={"vocal"})))

    assert depot.confirmes == []
    assert depot.dossiers == {}
    assert bilan.reclamations[0].statut == Statut.ECHEC


async def test_une_reclamation_en_echec_n_empeche_pas_les_autres() -> None:
    autre = reclamation([message("ok", "text", 1)], numero_commande="BA-2026-000077")
    depot = ReclamationsEnMemoire([reclamation([message("ko", "audio", 1)]), autre])

    await passage(contexte(depot, AnalyseurSimule(echoue_sur={"ko"})))

    assert list(depot.dossiers) == ["BA-2026-000077"]
    assert depot.confirmes == ["ack-ok"]


async def test_commande_introuvable_signalee_dans_les_incoherences() -> None:
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])], commandes={})

    await passage(contexte(depot))

    dossier = depot.dossiers[COMMANDE]
    assert dossier.client is None
    assert dossier.fiche.incoherences == [COMMANDE_INTROUVABLE]


async def test_outil_lire_commande_puis_fiche() -> None:
    autre = commande("BA-2026-000077")
    depot = ReclamationsEnMemoire([], commandes={"BA-2026-000077": autre})
    chat = modele(appel_outil("lire_commande", {"numero": "BA-2026-000077"}), appel_fiche())
    graphe = construire_graphe()
    entree = Entree(reclamation=reclamation([message("m1", "text", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(depot, chat=chat))

    assert depot.commandes_lues == [COMMANDE, "BA-2026-000077"]
    assert fin["fiche"].probleme == "produit_abime"
    assert fin["cout_usd"] > 0


CONTRADICTION = "La photo ne montre aucun dommage, contrairement à ce que dit le client."


async def test_reanalyse_d_un_media_contradictoire() -> None:
    analyseur = AnalyseurSimule()
    chat = modele(
        appel_outil(
            "reanalyser_media", {"message_id": "photo", "question": "Le produit est-il cassé ?"}
        ),
        appel_fiche(FICHE_ABIME | {"incoherences": [CONTRADICTION]}),
    )
    depot = ReclamationsEnMemoire([])
    graphe = construire_graphe()
    entree = Entree(reclamation=reclamation([message("photo", "image", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(depot, analyseur, chat))

    assert analyseur.appels[-1] == ("photo", "Le produit est-il cassé ?")
    assert fin["fiche"].incoherences == [CONTRADICTION]


async def test_trop_de_tours_echec_sans_confirmation() -> None:
    boucle = [appel_outil("lire_commande", {"numero": COMMANDE}, f"o{i}") for i in range(5)]
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])

    bilan = await passage(contexte(depot, chat=modele(*boucle), max_tours=3))

    assert bilan.reclamations[0].statut == Statut.ECHEC
    assert depot.confirmes == []


@pytest.mark.parametrize(
    ("type_", "noeud"),
    [
        ("text", "lire_texte"),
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

    assert fin["reclamation"].numero_commande == COMMANDE
    assert len(fin["dossier"].analyses) == 1


async def test_le_passage_vide_la_file_lot_apres_lot() -> None:
    class DeuxLots(ReclamationsEnMemoire):
        def __init__(self) -> None:
            super().__init__([])
            self._lots = [
                [reclamation([message("m1", "text", 1)])],
                [reclamation([message("m2", "text", 2)], numero_commande="BA-2026-000077")],
            ]

        async def en_attente(self) -> list[Reclamation]:
            return self._lots.pop(0) if self._lots else []

    depot = DeuxLots()

    bilan = await passage(contexte(depot, chat=modele(appel_fiche(), appel_fiche())))

    assert [r.commande for r in bilan.reclamations] == [COMMANDE, "BA-2026-000077"]
    assert sorted(depot.confirmes) == ["ack-m1", "ack-m2"]


async def test_le_modele_ne_peut_pas_declarer_la_commande_introuvable() -> None:
    chat = modele(appel_fiche(FICHE_ABIME | {"incoherences": [COMMANDE_INTROUVABLE]}))
    depot = ReclamationsEnMemoire([reclamation([message("m1", "text", 1)])])

    await passage(contexte(depot, chat=chat))

    assert depot.dossiers[COMMANDE].fiche.incoherences == []


def test_le_modele_sait_que_la_commande_est_introuvable() -> None:
    etat = {"reclamation": reclamation([]), "analyses": [], "commande": None}

    assert preparer_lecture(etat)["back_office"] == COMMANDE_INTROUVABLE
