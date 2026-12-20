import httpx
from doubles_acces import (
    AbonnementEnMemoire,
    BackOfficeEnMemoire,
    DossiersEnMemoire,
    message_pubsub,
)

from agent_reclamation.acces.back_office import BackOfficeHttp
from agent_reclamation.acces.pubsub import Tire
from agent_reclamation.acces.reclamations import DELAI_TRAITEMENT_SECONDES, ReclamationsGcp
from agent_reclamation.modeles.analyse import Analyse
from agent_reclamation.modeles.valeurs import TypeMessage

from doubles_agent import DOSSIER
from doubles_commande import COORDONNEES, reponse_api

A = "BA-2026-000003"
B = "BA-2026-000077"


def reclamations(
    tires: list[Tire], dossiers: DossiersEnMemoire | None = None, max_messages: int = 100
) -> tuple[ReclamationsGcp, AbonnementEnMemoire]:
    abonnement = AbonnementEnMemoire(tires)
    service = ReclamationsGcp(
        abonnement, dossiers or DossiersEnMemoire(), BackOfficeEnMemoire(), max_messages
    )
    return service, abonnement


async def test_aucun_message_aucune_reclamation() -> None:
    service, _ = reclamations([])
    assert await service.en_attente() == []


async def test_reclamations_par_commande_dans_l_ordre_d_envoi() -> None:
    service, abonnement = reclamations(
        [
            Tire("k1", message_pubsub("photo", A, 200, "image")),
            Tire("k2", message_pubsub("texte", B, 150)),
            Tire("k3", message_pubsub("vocal", A, 100, "audio", voice=True)),
        ]
    )

    lues = {r.numero_commande: r for r in await service.en_attente()}

    assert [m.id for m in lues[A].messages] == ["vocal", "photo"]
    assert lues[A].messages[0].vocal is True
    assert lues[A].messages[0].type == TypeMessage.AUDIO
    assert [m.id for m in lues[B].messages] == ["texte"]
    assert abonnement.delais == dict.fromkeys(["k1", "k2", "k3"], DELAI_TRAITEMENT_SECONDES)


async def test_message_republie_une_seule_fois_avec_ses_deux_ack_ids() -> None:
    service, _ = reclamations(
        [Tire("k1", message_pubsub("m1", A, 100)), Tire("k2", message_pubsub("m1", A, 100))]
    )

    (reclamation,) = await service.en_attente()

    assert [m.id for m in reclamation.messages] == ["m1"]
    assert reclamation.ack_ids() == ["k1", "k2"]


async def test_reclamation_porte_les_analyses_existantes() -> None:
    dossiers = DossiersEnMemoire()
    ancienne = Analyse(
        message_id="m0",
        type="text",
        envoye_a=1,
        lisible=True,
        langue=None,
        compris="cassé",
        modele="x",
    )
    dossiers.enregistrer(DOSSIER.model_copy(update={"numero_commande": A, "analyses": [ancienne]}))
    service, _ = reclamations([Tire("k1", message_pubsub("m1", A, 100))], dossiers)

    (reclamation,) = await service.en_attente()

    assert reclamation.analyses_existantes == [ancienne]
    assert [m.id for m in reclamation.nouveaux_messages()] == ["m1"]


async def test_message_hors_contrat_confirme_et_ignore() -> None:
    illisible = Tire("k1", b"pas du json")
    type_inconnu = Tire("k2", message_pubsub("m0", A, 1, "sticker"))
    service, abonnement = reclamations(
        [illisible, type_inconnu, Tire("k3", message_pubsub("m1", A, 1))]
    )

    (reclamation,) = await service.en_attente()

    assert abonnement.confirmes == ["k1", "k2"]
    assert [m.id for m in reclamation.messages] == ["m1"]


async def test_enregistrer_et_confirmer() -> None:
    dossiers = DossiersEnMemoire()
    service, abonnement = reclamations([], dossiers)

    await service.enregistrer(DOSSIER)
    await service.confirmer(["k1"])

    assert dossiers.dossiers[A] == DOSSIER
    assert abonnement.confirmes == ["k1"]


def back_office(statut: int, corps: dict) -> BackOfficeHttp:
    transport = httpx.MockTransport(lambda _: httpx.Response(statut, json=corps))
    return BackOfficeHttp(httpx.Client(transport=transport), "https://back-office")


def test_toute_la_commande_sans_coordonnees_personnelles() -> None:
    commande = back_office(200, reponse_api()).commande("BA-2026-000002")

    assert commande.customer.nom_complet == "Camille Exemple"
    assert commande.payments[0].status == "succeeded"
    transmis = commande.model_dump_json()
    for coordonnee in COORDONNEES.values():
        assert coordonnee not in transmis


def test_une_commande_absente_du_back_office_vaut_none() -> None:
    assert back_office(404, {"detail": "inconnue"}).commande(A) is None


async def test_commande_inconnue() -> None:
    service, _ = reclamations([])
    assert await service.commande("BA-0000-000000") is None


async def test_lot_suivant_quand_le_premier_n_est_qu_illisible() -> None:
    service, abonnement = reclamations(
        [Tire("k1", b"pas du json"), Tire("k2", message_pubsub("m1", A, 1))], max_messages=1
    )

    (reclamation,) = await service.en_attente()

    assert abonnement.confirmes == ["k1"]
    assert [m.id for m in reclamation.messages] == ["m1"]
