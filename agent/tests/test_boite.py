from agent_reclamation.boite.service import DELAI_TRAITEMENT_SECONDES, BoiteReceptionDirecte
from agent_reclamation.modeles.recu import Tire

from doubles_boite import (
    COMMANDE_MUNOZ,
    AbonnementEnMemoire,
    BackOfficeEnMemoire,
    FichesEnMemoire,
    message_pubsub,
)

A = "BA-2026-000003"
B = "BA-2026-000077"


def boite(tires: list[Tire], fiches: FichesEnMemoire | None = None, commandes=None):
    abonnement = AbonnementEnMemoire(tires)
    service = BoiteReceptionDirecte(
        abonnement, fiches or FichesEnMemoire(), BackOfficeEnMemoire(commandes or {})
    )
    return service, abonnement


async def test_aucun_message_aucun_paquet() -> None:
    service, _ = boite([])
    assert await service.lire() == []


async def test_paquets_par_commande_dans_l_ordre_d_envoi() -> None:
    service, abonnement = boite(
        [
            Tire("k1", message_pubsub("photo", A, 200, "image")),
            Tire("k2", message_pubsub("texte", B, 150)),
            Tire("k3", message_pubsub("vocal", A, 100, "audio", voice=True)),
        ]
    )

    paquets = {p["commande"]: p for p in await service.lire()}

    assert [r["id"] for r in paquets[A]["recus"]] == ["vocal", "photo"]
    assert paquets[A]["recus"][0]["vocal"] is True
    assert [r["id"] for r in paquets[B]["recus"]] == ["texte"]
    assert abonnement.delais == dict.fromkeys(["k1", "k2", "k3"], DELAI_TRAITEMENT_SECONDES)


async def test_message_republie_une_seule_fois_avec_ses_deux_ack_ids() -> None:
    service, _ = boite(
        [Tire("k1", message_pubsub("m1", A, 100)), Tire("k2", message_pubsub("m1", A, 100))]
    )

    (paquet,) = await service.lire()

    assert [r["id"] for r in paquet["recus"]] == ["m1"]
    assert paquet["recus"][0]["ack_ids"] == ["k1", "k2"]


async def test_paquet_porte_les_analyses_existantes() -> None:
    fiches = FichesEnMemoire()
    fiches.enregistrer(A, {"probleme": "abime"}, [{"message_id": "m0", "contenu": "cassé"}])
    service, _ = boite([Tire("k1", message_pubsub("m1", A, 100))], fiches)

    (paquet,) = await service.lire()

    assert "fiche_existante" not in paquet
    assert paquet["analyses_existantes"] == [{"message_id": "m0", "contenu": "cassé"}]


async def test_message_hors_contrat_confirme_et_ignore() -> None:
    illisible = Tire("k1", b"pas du json")
    service, abonnement = boite([illisible, Tire("k2", message_pubsub("m1", A, 1))])

    (paquet,) = await service.lire()

    assert abonnement.confirmes == ["k1"]
    assert [r["id"] for r in paquet["recus"]] == ["m1"]


async def test_enregistrer_confirmer_relacher() -> None:
    fiches = FichesEnMemoire()
    service, abonnement = boite([], fiches)

    await service.enregistrer_fiche(A, {"probleme": "retard"}, [{"message_id": "m1"}])
    await service.confirmer(["k1"])
    await service.relacher(["k2"])

    assert fiches.fiches[A] == {"probleme": "retard"}
    assert abonnement.confirmes == ["k1"]
    assert abonnement.delais == {"k2": 0}


async def test_lire_commande_sans_coordonnees_personnelles() -> None:
    service, _ = boite([], commandes={A: COMMANDE_MUNOZ})

    commande = await service.lire_commande(A)

    assert commande["trouvee"] is True
    assert commande["client"] == "Alex Munoz"
    assert commande["articles"] == ["2 x Babouches"]
    assert commande["livraisons"][0]["livree_le"] == "2026-06-10"
    assert "x@y.fr" not in str(commande)


async def test_lire_commande_inconnue() -> None:
    service, _ = boite([])
    assert await service.lire_commande("BA-0000-000000") == {
        "numero": "BA-0000-000000",
        "trouvee": False,
    }
