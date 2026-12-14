"""Consigne du nœud `rediger_fiche`."""

FICHE = (
    "Rédige la fiche de cette réclamation à partir de TOUTES les analyses, dans l'ordre d'envoi : "
    "un message récent peut corriger un plus ancien (le client se calme, change de demande). "
    "Choisis chaque valeur dans sa liste ; `autre` si aucune ne convient. Urgence haute : "
    "détresse, montant important, menace de recours, client sans nouvelles depuis longtemps. "
    "Les deux résumés disent la même chose : français, puis darija ALGÉRIENNE parlée en lettres "
    "arabes, jamais d'arabe littéraire ni de darija marocaine (écrire « الكليان راهو يقول بلي "
    "سحبولو الدراهم زوج خطرات وحاب يردولو دراهمو », pas « العميل يبلغ عن خصم مزدوج » ni "
    "« كيقول ... جوج مرات »). Cite comme "
    "preuves les messages qui apportent un fait. `manques` : `piece_absente` si une pièce "
    "attendue manque (photo du dommage, capture du prélèvement), `information_absente` s'il "
    "manque un détail pour comprendre la demande, `contradiction` si un média contredit le "
    "client (avec son `message_id`). "
    "Outils : `lire_commande` si le client cite une AUTRE commande ; "
    "`reanalyser_media` si un média semble contredire ses dires. Termine en rendant la fiche "
    "(`FicheModele`)."
)
