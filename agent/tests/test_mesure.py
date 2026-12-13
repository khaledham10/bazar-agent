from agent_reclamation.evaluation.mesure import mesurer, rapport_markdown
from agent_reclamation.evaluation.rejeu import Execution, message_du_chat
from agent_reclamation.modeles.reclamation import Media, Message


def fiche(probleme: str, client: str = "Alex Munoz") -> dict:
    return {
        "probleme": probleme,
        "client": client,
        "autre_commande": None,
        "demande": "remboursement",
        "emotion": "calme",
        "urgence": "normale",
        "langue_dominante": "darija",
    }


def corrige(commande: str, langue: str, probleme: str) -> dict:
    return {"commande": commande, "langue": langue, "fiche": fiche(probleme)}


def test_darija_sous_le_seuil() -> None:
    attendus = [corrige(f"D{i}", "darija", "produit_abime") for i in range(8)]
    executions = [
        Execution(f"D{i}", "flash", fiche("produit_abime" if i < 6 else "retard"), 0.01, 2.0)
        for i in range(8)
    ]

    bilan = mesurer("flash", executions, attendus)

    assert bilan.justesse["probleme"]["darija"] == 0.75
    assert bilan.seuil_atteint is False
    assert "75%" in rapport_markdown([bilan], "2026-12-13")


def test_seuil_atteint_cout_et_delai_moyens() -> None:
    attendus = [corrige("F1", "francais", "retard"), corrige("A1", "arabe", "retard")]
    executions = [
        Execution("F1", "pro", fiche("retard"), 0.02, 3.0),
        Execution("A1", "pro", fiche("retard"), 0.04, 5.0),
    ]

    bilan = mesurer("pro", executions, attendus)

    assert bilan.seuil_atteint is True
    assert bilan.duree_moyenne_s == 4.0
    assert round(bilan.cout_moyen_eur, 4) == round(0.03 * 0.86, 4)


def test_echec_compte_faux_et_mauvais_client() -> None:
    attendus = [corrige("X1", "francais", "retard"), corrige("X2", "francais", "retard")]
    executions = [
        Execution("X1", "flash", None, 0.0, 1.0, erreur="Gemini"),
        Execution("X2", "flash", fiche("retard", client="Autre Client"), 0.0, 1.0),
    ]

    bilan = mesurer("flash", executions, attendus)

    assert bilan.justesse["commande"]["francais"] == 0.0
    assert bilan.justesse["probleme"]["francais"] == 0.5
    assert bilan.echecs == 1


def test_message_du_chat_devient_un_message() -> None:
    document = {
        "sent_at": 5,
        "content": {"type": "audio", "text": None, "voice": True},
        "gcs_uri": "gs://b/c/m.webm",
        "mime_type": "audio/webm",
    }

    assert message_du_chat("m", document) == Message(
        id="m",
        type="audio",
        envoye_a=5,
        vocal=True,
        media=Media(gcs_uri="gs://b/c/m.webm", mime_type="audio/webm"),
    )
