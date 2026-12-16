"""Ce que l'agent sait d'une commande du back-office, sans coordonnées personnelles."""

from pydantic import BaseModel, Field

from agent_reclamation.typage import JsonObject


class CommandeInfo(BaseModel):
    numero: str
    trouvee: bool
    client: str | None = None
    client_id: int | None = None
    statut: str | None = None
    commande: JsonObject = Field(default_factory=dict)
    """Toute la commande telle que la donne le back-office (lignes, montants, paiements,
    remboursements, avoirs, livraisons, facture, actions) ; du client, seuls id et nom."""

    @classmethod
    def introuvable(cls, numero: str) -> "CommandeInfo":
        return cls(numero=numero, trouvee=False)
