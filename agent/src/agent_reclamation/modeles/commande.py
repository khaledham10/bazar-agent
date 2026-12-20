"""Commande du back-office, sans coordonnées personnelles ; `None` si elle est introuvable."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer, computed_field

COMMANDE_INTROUVABLE = "Commande introuvable dans le back-office."

Euros = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
"""Exact dans le code, écrit en nombre dans le JSON que lit le modèle."""


class StatutCommande(StrEnum):
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class Immuable(BaseModel):
    model_config = ConfigDict(frozen=True)


class Customer(Immuable):
    """Ni e-mail, ni téléphone, ni adresse : ils ne doivent jamais atteindre le modèle."""

    id: int
    first_name: str
    last_name: str

    @computed_field
    @property
    def nom_complet(self) -> str:
        """Donné aussi au modèle : avec un nom en deux morceaux, il ne voit plus que deux
        commandes sont à deux clients différents (cas 06 de l'évaluation)."""
        return f"{self.first_name} {self.last_name}"


class OrderLine(Immuable):
    sku: str
    product_name: str
    quantity: int
    unit_price: Euros
    total: Euros


class Invoice(Immuable):
    number: str
    issued_at: datetime
    total: Euros


class Shipment(Immuable):
    carrier: str
    tracking_number: str
    status: str
    shipped_at: date | None
    expected_at: date
    delivered_at: date | None
    is_reshipment: bool


class Payment(Immuable):
    method: str
    status: str
    amount: Euros
    paid_at: datetime


class Refund(Immuable):
    id: int
    amount: Euros
    created_at: datetime


class CreditNote(Immuable):
    id: int
    customer_id: int
    amount: Euros
    created_at: datetime


class Action(Immuable):
    type: str
    reason: str
    amount: Euros | None
    created_at: datetime


class Commande(Immuable):
    """Toute la commande du back-office, avec la structure et les noms de son API."""

    number: str
    status: StatutCommande
    placed_at: datetime
    customer: Customer
    lines: list[OrderLine]
    invoice: Invoice
    shipments: list[Shipment]
    payments: list[Payment]
    refunds: list[Refund]
    credit_notes: list[CreditNote]
    actions: list[Action]
    paid_total: Euros
    """Somme des paiements réussis."""
    refunded_total: Euros
