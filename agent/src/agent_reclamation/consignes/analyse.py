"""Consignes des nœuds d'analyse : une par type de message, plus la règle commune."""

PAR_TYPE = {
    "text": "Analyse ce message écrit du client.",
    "audio": (
        "Écoute ce message vocal. Transcris les paroles mot à mot (darija en lettres arabes), "
        "puis dis ce que le client veut dire."
    ),
    "image": (
        "Regarde cette image envoyée par le client. Décris ce qui est visible, en particulier "
        "un dommage, un emballage, une étiquette ou un écran de paiement."
    ),
    "video": (
        "Regarde et écoute cette vidéo. Décris ce qui est visible et transcris les paroles "
        "éventuelles (darija en lettres arabes)."
    ),
    "document": (
        "Lis ce document (facture, capture, relevé). Relève ce qui compte pour la réclamation : "
        "montants, dates, n° de commande, anomalies."
    ),
}

ANALYSE = (
    "Réponds pour ce seul message. `langue` : la langue des paroles ou du texte, vide s'il n'y "
    "en a pas. `emotion` : celle du client dans ce message ; pour un vocal, écoute le ton "
    "(cris, pleurs, voix tremblante), pas seulement les mots. `lisible` faux si le fichier est "
    "vide, corrompu ou sans rapport. N'invente rien."
)
