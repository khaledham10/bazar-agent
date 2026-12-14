"""Consigne du nœud `rediger_fiche`."""

FICHE = (
    "Rédige la fiche de cette réclamation à partir de TOUTES les analyses, dans l'ordre d'envoi : "
    "un message récent peut corriger un plus ancien (le client se calme, change de demande). "
    "Choisis chaque valeur dans sa liste ; `autre` si aucune ne convient. Urgence haute : "
    "détresse, montant important, menace de recours, client sans nouvelles depuis longtemps. "
    "Les deux résumés disent la même chose : français, puis darija ALGÉRIENNE parlée en lettres "
    "arabes, jamais d'arabe littéraire ni de darija marocaine (écrire « الكليان راهو يقول بلي "
    "سحبولو الدراهم زوج خطرات وحاب يردولو دراهمو », pas « العميل يبلغ عن خصم مزدوج » ni "
    "« كيقول ... جوج مرات »). Note "
    "dans `incoherences`, une phrase chacune, ce qui ne colle pas : entre messages (un média "
    "contredit le client), ou entre messages et back-office (statut, articles, nom du client). "
    "Outils : `lire_commande` si le client cite une AUTRE commande ; "
    "`reanalyser_media` si un média semble contredire ses dires. Termine en rendant la fiche "
    "(`FicheModele`)."
)
