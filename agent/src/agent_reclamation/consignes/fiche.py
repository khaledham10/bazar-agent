"""Consigne du nœud `rediger_fiche`."""

FICHE = (
    "Rédige la fiche de cette réclamation à partir de TOUTES les analyses, dans l'ordre d'envoi : "
    "un message récent peut corriger un plus ancien (le client se calme, change de demande). "
    "Choisis chaque valeur dans sa liste ; `autre` si aucune ne convient. Urgence haute : "
    "détresse, montant important, menace de recours, client sans nouvelles depuis longtemps. "
    "Les deux résumés disent la même chose : français, puis darija marocaine PARLÉE en lettres "
    "arabes, jamais d'arabe littéraire (écrire « الكليان كيقول بلي تقطعو ليه الفلوس جوج مرات "
    "وبغا يرجعو ليه », pas « العميل يبلغ عن خصم مزدوج »). Cite comme "
    "preuves les messages qui apportent un fait. Si un média contredit le client, écris-le dans "
    "`manques`. Outils : `lire_commande` si le client cite une AUTRE commande ; "
    "`reanalyser_media` si un média semble contredire ses dires. Termine en appelant `FicheModele`."
)
