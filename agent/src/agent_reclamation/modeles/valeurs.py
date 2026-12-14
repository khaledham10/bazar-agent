"""Valeurs fermées des messages, de l'analyse et de la fiche."""

from enum import StrEnum


class TypeMessage(StrEnum):
    """Types publiés par le webhook du chat."""

    TEXTE = "text"
    AUDIO = "audio"
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"


class Langue(StrEnum):
    FRANCAIS = "francais"
    DARIJA = "darija"
    ARABE = "arabe"
    MELANGE = "melange"


class Probleme(StrEnum):
    RETARD = "retard"
    COLIS_PERDU = "colis_perdu"
    LIVRE_NON_RECU = "livre_non_recu"
    PRODUIT_ABIME = "produit_abime"
    DOUBLE_PRELEVEMENT = "double_prelevement"
    MONTANT_INCORRECT = "montant_incorrect"
    REMBOURSEMENT_EN_ATTENTE = "remboursement_en_attente"
    OU_EST_MA_COMMANDE = "ou_est_ma_commande"
    AUTRE = "autre"


class Demande(StrEnum):
    REMBOURSEMENT = "remboursement"
    REMPLACEMENT = "remplacement"
    INFORMATION = "information"
    ANNULATION = "annulation"
    AUTRE = "autre"


class Emotion(StrEnum):
    CALME = "calme"
    INQUIET = "inquiet"
    MECONTENT = "mecontent"
    EN_COLERE = "en_colere"
    DETRESSE = "detresse"


class Urgence(StrEnum):
    BASSE = "basse"
    NORMALE = "normale"
    HAUTE = "haute"


class TypeManque(StrEnum):
    PIECE_ABSENTE = "piece_absente"
    """Une pièce attendue n'a pas été envoyée (photo du dommage, reçu, capture du prélèvement)."""
    INFORMATION_ABSENTE = "information_absente"
    """Il manque un détail pour comprendre la demande (article concerné, montant, date)."""
    CONTRADICTION = "contradiction"
    """Un média ou un message contredit ce que dit le client."""
    COMMANDE_INTROUVABLE = "commande_introuvable"
    """Le n° de commande n'existe pas dans le back-office (ajouté par le code)."""
