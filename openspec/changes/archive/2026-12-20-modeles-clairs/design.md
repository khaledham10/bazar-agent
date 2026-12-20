# Conception technique

## Contexte

- Le code ne relit dans Firestore que `analyses`, dont la forme ne change pas.
- Le LLM de la fiche lit la commande en JSON et voit le nom du modèle de sortie : les deux changent.
- Le back-office donne les montants en nombres ; le LLM doit continuer à les lire ainsi.

## Architecture

```mermaid
erDiagram
    DOSSIER ||--|| FICHE : contient
    DOSSIER ||--o{ ANALYSE : contient
    DOSSIER }o--o| COMMANDE : "client et statut copiés"
    DOSSIER {
        string numero_commande
        string client
        string statut_commande
        string traitement
        json version
    }
    FICHE {
        string probleme
        string demande
        string urgence
        string resume_fr
        list incoherences
    }
    COMMANDE {
        string number
        string status
        datetime placed_at
        decimal paid_total
        decimal refunded_total
    }
```

État du graphe : `reclamation`, `analyses`, `commande`, `fiche`, `traitement`, `dossier`, `cout_usd`, `jetons`.

## Décisions

- **Commande introuvable = `None`** : le type oblige à traiter le cas. Écarté : l'enveloppe avec `trouvee`.
- **Noms de l'API dans `Commande`** : même structure que Swagger. Écarté : traduction par alias.
- **`Customer` sans e-mail, téléphone ni adresse** : un champ absent du modèle ne peut pas atteindre le LLM. Écarté : filtre sur un dictionnaire.
- **`nom_complet` ajouté à `Customer`** : avec le nom en deux morceaux, le LLM ne voit plus que deux commandes ont deux clients différents (cas 06 : 0/6 sans, 6/6 avec).
- **Montants en `Decimal`, écrits en nombres en JSON** : calcul exact, lecture inchangée pour le LLM. Écarté : `float`.
- **Composition pour `Dossier`** : on voit ce que le LLM a écrit et ce que le code a ajouté. Écarté : héritage.

## Risques

- [La fiche est moins bonne, car le LLM lit un texte un peu différent] → même évaluation avant et après, sans baisse sous les seuils.
- [Un champ inattendu du back-office fait échouer la lecture] → test sur une réponse complète de l'API.
