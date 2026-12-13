import itertools

import pytest

from agent_reclamation.contexte import Contexte
from agent_reclamation.graphe import construire_graphe
from agent_reclamation.graphe.aretes.router_analyses import router_analyses
from agent_reclamation.graphe.noeuds.enregistrer import COMMANDE_INTROUVABLE
from agent_reclamation.modeles import etat_initial
from agent_reclamation.passage import Cadence, passage

from doubles_agent import (
    COMMANDE,
    FICHE_ABIME,
    AnalyseurSimule,
    BoiteEnMemoire,
    appel_fiche,
    appel_outil,
    modele,
    paquet,
    recu,
)


def contexte(boite, analyseur=None, chat=None, **reglages) -> Contexte:
    return Contexte(
        boite=boite,
        analyseur=analyseur or AnalyseurSimule(),
        modele_chat=chat or modele(appel_fiche()),
        nom_modele="gemini-2.5-flash",
        **reglages,
    )


async def test_aucun_message() -> None:
    boite = BoiteEnMemoire([])
    assert await passage(contexte(boite)) == {"reclamations": []}
    assert boite.fiches == {}


async def test_vocal_et_photo_donnent_une_fiche_puis_confirmation() -> None:
    boite = BoiteEnMemoire([paquet([recu("vocal", "audio", 100), recu("photo", "image", 200)])])
    analyseur = AnalyseurSimule()

    bilan = await passage(contexte(boite, analyseur))

    fiche = boite.fiches[COMMANDE]
    assert fiche["probleme"] == "produit_abime"
    assert fiche["client"] == "Alex Munoz"
    assert fiche["nb_messages"] == 2
    assert sorted(a["message_id"] for a in boite.analyses[COMMANDE]) == ["photo", "vocal"]
    assert sorted(appel[0] for appel in analyseur.appels) == ["photo", "vocal"]
    assert boite.journal == [f"enregistrer:{COMMANDE}", "confirmer"]
    assert sorted(boite.confirmes) == ["ack-photo", "ack-vocal"]
    assert bilan["reclamations"][0]["statut"] == "traite"
    assert bilan["reclamations"][0]["cout_usd"] > 0


async def test_message_deja_analyse_confirme_sans_reanalyse() -> None:
    deja = {"message_id": "m1", "type": "text", "envoye_a": 1, "compris": "x"}
    boite = BoiteEnMemoire([paquet([recu("m1", "text", 1, "ack-2")], [deja])])
    analyseur = AnalyseurSimule()

    bilan = await passage(contexte(boite, analyseur, chat=modele()))

    assert analyseur.appels == []
    assert boite.fiches == {}
    assert boite.confirmes == ["ack-2"]
    assert bilan["reclamations"][0]["statut"] == "doublon"


async def test_panne_d_analyse_aucune_confirmation_et_relache() -> None:
    boite = BoiteEnMemoire([paquet([recu("vocal", "audio", 100)])])

    bilan = await passage(contexte(boite, AnalyseurSimule(echoue_sur={"vocal"})))

    assert boite.confirmes == []
    assert boite.fiches == {}
    assert boite.relaches == ["ack-vocal"]
    assert bilan["reclamations"][0]["statut"] == "echec"


async def test_une_reclamation_en_echec_n_empeche_pas_les_autres() -> None:
    autre = paquet([recu("ok", "text", 1)]) | {"commande": "BA-2026-000077"}
    boite = BoiteEnMemoire([paquet([recu("ko", "audio", 1)]), autre])

    await passage(contexte(boite, AnalyseurSimule(echoue_sur={"ko"})))

    assert list(boite.fiches) == ["BA-2026-000077"]
    assert boite.confirmes == ["ack-ok"]
    assert boite.relaches == ["ack-ko"]


async def test_passage_trop_long_relache_les_reclamations_restantes() -> None:
    temps = itertools.chain([0.0], itertools.repeat(300.0))
    boite = BoiteEnMemoire([paquet([recu("m1", "text", 1)])])

    bilan = await passage(contexte(boite), Cadence(horloge=lambda: next(temps)))

    assert bilan["reclamations"][0]["statut"] == "reporte"
    assert boite.relaches == ["ack-m1"]
    assert boite.confirmes == []


async def test_commande_introuvable_signalee_dans_les_manques() -> None:
    boite = BoiteEnMemoire([paquet([recu("m1", "text", 1)])], commandes={})

    await passage(contexte(boite))

    fiche = boite.fiches[COMMANDE]
    assert fiche["client"] is None
    assert COMMANDE_INTROUVABLE in fiche["manques"]


async def test_outil_lire_commande_puis_fiche() -> None:
    autre = {"numero": "BA-2026-000077", "trouvee": True, "client": "Alex Munoz"}
    boite = BoiteEnMemoire([], commandes={"BA-2026-000077": autre})
    chat = modele(appel_outil("lire_commande", {"numero": "BA-2026-000077"}), appel_fiche())
    graphe = construire_graphe()
    entree = etat_initial(paquet([recu("m1", "text", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(boite, chat=chat))

    messages_outils = [m for m in fin["messages"] if m.type == "tool"]
    assert "Alex Munoz" in messages_outils[0].content
    assert fin["tours"] == 2
    assert fin["fiche"].probleme == "produit_abime"


async def test_reanalyse_d_un_media_contradictoire() -> None:
    analyseur = AnalyseurSimule()
    chat = modele(
        appel_outil(
            "reanalyser_media", {"message_id": "photo", "question": "Le produit est-il cassé ?"}
        ),
        appel_fiche(FICHE_ABIME | {"manques": ["La photo ne montre aucun dommage."]}),
    )
    boite = BoiteEnMemoire([])
    graphe = construire_graphe()
    entree = etat_initial(paquet([recu("photo", "image", 1)]))

    fin = await graphe.ainvoke(entree, context=contexte(boite, analyseur, chat))

    assert analyseur.appels[-1] == ("photo", "Le produit est-il cassé ?")
    assert fin["fiche"].manques[0] == "La photo ne montre aucun dommage."


async def test_trop_de_tours_echec_sans_confirmation() -> None:
    boucle = [appel_outil("lire_commande", {"numero": COMMANDE}, f"o{i}") for i in range(5)]
    boite = BoiteEnMemoire([paquet([recu("m1", "text", 1)])])

    bilan = await passage(contexte(boite, chat=modele(*boucle), max_tours=3))

    assert bilan["reclamations"][0]["statut"] == "echec"
    assert boite.confirmes == []


@pytest.mark.parametrize(
    ("type_", "noeud"),
    [
        ("text", "analyser_texte"),
        ("audio", "analyser_audio"),
        ("image", "analyser_image"),
        ("video", "analyser_video"),
        ("document", "analyser_document"),
        ("sticker", "analyser_document"),
    ],
)
def test_router_par_type(type_: str, noeud: str) -> None:
    envois = router_analyses({"paquet": paquet([recu("m", type_, 1)])})
    assert [envoi.node for envoi in envois] == [noeud]


def test_le_modele_lit_l_emotion_de_chaque_message() -> None:
    from agent_reclamation.graphe.noeuds.rediger_fiche import pour_lecture

    analyse = {"message_id": "v", "type": "audio", "envoye_a": 0, "emotion": "en_colere"}

    assert pour_lecture(analyse)["emotion"] == "en_colere"
