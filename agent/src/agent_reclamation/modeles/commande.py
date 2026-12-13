"""Ce que la fiche retient d'une commande du back-office, sans coordonnées personnelles."""

from pydantic import BaseModel, Field


class Livraison(BaseModel):
    statut: str
    transporteur: str
    prevue_le: str | None = None
    livree_le: str | None = None


class CommandeInfo(BaseModel):
    numero: str
    trouvee: bool
    client: str | None = None
    client_id: int | None = None
    statut: str | None = None
    passee_le: str | None = None
    articles: list[str] = Field(default_factory=list)
    livraisons: list[Livraison] = Field(default_factory=list)

    @classmethod
    def introuvable(cls, numero: str) -> "CommandeInfo":
        return cls(numero=numero, trouvee=False)
