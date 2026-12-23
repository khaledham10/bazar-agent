from decimal import Decimal

from langchain_core.tools import BaseTool
from langchain_core.utils.function_calling import convert_to_openai_tool

from agent_reclamation.traitements.paiement.modeles import Demande, TypeDemande
from agent_reclamation.traitements.paiement.outils import creer_outils

from doubles_paiement import DATE_COMMANDE, NUMERO, BackOfficeSimule, PolitiqueSimulee, commande


def outils(
    bo: BackOfficeSimule, demandes: list[Demande], politique: PolitiqueSimulee | None = None
) -> dict[str, BaseTool]:
    crees = creer_outils(NUMERO, DATE_COMMANDE, bo, politique or PolitiqueSimulee(), demandes)
    return {o.name: o for o in crees}


def test_le_modele_ne_peut_donner_qu_un_motif_une_raison_ou_une_question() -> None:
    arguments = {
        nom: list(o.args) for nom, o in outils(BackOfficeSimule(commande(1, 1)), []).items()
    }

    assert arguments == {
        "rembourser_ecart": ["motif"],
        "annuler_commande": ["motif"],
        "transmettre_a_un_conseiller": ["raison"],
        "chercher_politique": ["question"],
    }


def test_chaque_parametre_est_decrit_au_modele() -> None:
    crees = outils(BackOfficeSimule(commande(1, 1)), [])

    schemas = [convert_to_openai_tool(o)["function"]["parameters"] for o in crees.values()]

    descriptions = [p.get("description") for s in schemas for p in s["properties"].values()]
    assert len(descriptions) == 4 and all(descriptions)


def test_un_trop_percu_sous_le_plafond_est_rembourse() -> None:
    bo, demandes = BackOfficeSimule(commande(1154.91, 1131.91)), []

    texte = outils(bo, demandes)["rembourser_ecart"].invoke({"motif": "Trop-perçu"})

    assert texte == "Remboursé : 23.00 €."
    assert bo.remboursements == [Decimal("23.00")] and demandes == []


def test_appeler_deux_fois_l_outil_ne_rembourse_pas_deux_fois() -> None:
    bo = BackOfficeSimule(commande(1154.91, 1131.91))
    rembourser = outils(bo, [])["rembourser_ecart"]

    rembourser.invoke({"motif": "Trop-perçu"})
    deuxieme = rembourser.invoke({"motif": "Trop-perçu"})

    assert bo.remboursements == [Decimal("23.00")]
    assert deuxieme.startswith("Rien remboursé")


def test_un_ecart_deja_rembourse_en_partie_ne_rend_que_le_reste() -> None:
    bo = BackOfficeSimule(commande(1071.96, 535.98, rembourse=500))

    texte = outils(bo, [])["rembourser_ecart"].invoke({"motif": "Double prélèvement"})

    assert texte == "Remboursé : 35.98 €."


def test_au_dessus_du_plafond_une_demande_attend_un_conseiller() -> None:
    bo, demandes = BackOfficeSimule(commande(1071.96, 535.98)), []

    texte = outils(bo, demandes)["rembourser_ecart"].invoke({"motif": "Double prélèvement"})

    assert "535.98 €" in texte and "un conseiller doit valider" in texte
    assert bo.remboursements == []
    assert demandes == [
        Demande(TypeDemande.REMBOURSEMENT, NUMERO, "Double prélèvement", Decimal("535.98"))
    ]


def test_sans_ecart_l_outil_le_dit_au_modele() -> None:
    texte = outils(BackOfficeSimule(commande(207.98, 207.98)), [])["rembourser_ecart"].invoke(
        {"motif": "Le client dit avoir payé deux fois"}
    )

    assert texte.startswith("Rien remboursé")


def test_un_refus_du_back_office_est_rendu_au_modele() -> None:
    bo = BackOfficeSimule(commande(1154.91, 1131.91), refus="Remboursement refusé : plafond.")

    texte = outils(bo, [])["rembourser_ecart"].invoke({"motif": "Trop-perçu"})

    assert texte == "Refusé : Remboursement refusé : plafond."


def test_une_commande_non_expediee_est_annulee_sans_conseiller() -> None:
    bo, demandes = BackOfficeSimule(commande(80, 80, statut="paid")), []

    texte = outils(bo, demandes)["annuler_commande"].invoke({"motif": "Le client annule"})

    assert texte == "Commande annulée ; 80.00 € remboursés."
    assert bo.annulations == [NUMERO] and demandes == []


def test_une_commande_expediee_entre_temps_est_refusee_par_le_back_office() -> None:
    refus = "Annulation refusée : la commande est déjà expédiée."
    bo = BackOfficeSimule(commande(80, 80, statut="paid"), refus=refus)

    texte = outils(bo, [])["annuler_commande"].invoke({"motif": "Le client annule"})

    assert texte == f"Refusé : {refus}"


def test_une_commande_expediee_ne_peut_pas_etre_annulee() -> None:
    bo, demandes = BackOfficeSimule(commande(80, 80, statut="shipped")), []

    texte = outils(bo, demandes)["annuler_commande"].invoke({"motif": "Le client annule"})

    assert texte.startswith("Annulation impossible") and bo.annulations == []


def test_transmettre_note_la_raison_pour_le_conseiller() -> None:
    demandes: list[Demande] = []

    outils(BackOfficeSimule(commande(1, 1)), demandes)["transmettre_a_un_conseiller"].invoke(
        {"raison": "Le client demande un geste commercial"}
    )

    assert demandes == [
        Demande(TypeDemande.TRANSMISSION, NUMERO, "Le client demande un geste commercial")
    ]


async def test_la_politique_est_cherchee_a_la_date_de_la_commande() -> None:
    politique = PolitiqueSimulee()

    chercher = outils(BackOfficeSimule(commande(1, 1)), [], politique)["chercher_politique"]

    passages = await chercher.ainvoke({"question": "délai de remboursement d'un trop-perçu"})

    assert politique.recherches == [("délai de remboursement d'un trop-perçu", DATE_COMMANDE, 5)]
    assert passages[0]["identifiant"] == "PAI-6@cgv-paiement-v1"
