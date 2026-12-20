"""Réponse complète de `GET /orders/{numéro}`, telle que la donne le back-office."""

from agent_reclamation.modeles.commande import Commande
from agent_reclamation.typage import JsonObject

COORDONNEES = {
    "email": "camille.exemple@example.com",
    "phone": "+33 (0)1 00 00 00 00",
    "address": "1, rue de l'Exemple",
    "postal_code": "75000",
    "city": "Paris",
}


def reponse_api(
    paid_total: float = 394.95, invoice_total: float = 394.95, refunded_total: float = 0
) -> JsonObject:
    return {
        "number": "BA-2026-000002",
        "status": "delivered",
        "placed_at": "2026-06-04T07:35:29",
        "customer": {"id": 308, "first_name": "Camille", "last_name": "Exemple", **COORDONNEES},
        "lines": [
            {
                "sku": "SKU-00044",
                "product_name": "Miroir rotin terracotta, petit modèle",
                "quantity": 1,
                "unit_price": 394.95,
                "total": 394.95,
            }
        ],
        "invoice": {
            "number": "FA-2026-000002",
            "issued_at": "2026-06-04T07:35:29",
            "total": invoice_total,
        },
        "shipments": [
            {
                "carrier": "Mondial Relay",
                "tracking_number": "MO7998261293",
                "status": "delivered",
                "shipped_at": "2026-06-05",
                "expected_at": "2026-06-07",
                "delivered_at": None,
                "is_reshipment": False,
            }
        ],
        "payments": [
            {
                "method": "card",
                "status": "succeeded",
                "amount": paid_total,
                "paid_at": "2026-06-04T07:36:29",
            }
        ],
        "refunds": [{"id": 7, "amount": 10.0, "created_at": "2026-06-08T09:00:00"}],
        "credit_notes": [
            {"id": 3, "customer_id": 308, "amount": 5.5, "created_at": "2026-06-08T09:00:00"}
        ],
        "actions": [
            {
                "type": "reshipment",
                "reason": "Colis perdu",
                "amount": None,
                "created_at": "2026-06-08T09:00:00",
            }
        ],
        "paid_total": paid_total,
        "refunded_total": refunded_total,
    }


def commande(numero: str, first_name: str = "Alex", last_name: str = "Munoz") -> Commande:
    client = {"id": 625, "first_name": first_name, "last_name": last_name}
    return Commande.model_validate(reponse_api() | {"number": numero, "customer": client})
