"""Messages fixes au client, rédigés par le code et jamais par le modèle (RG-P13)."""

from decimal import Decimal

MESSAGE_ATTENTE = (
    "Bonjour, votre demande est en cours de vérification par un conseiller. Nous revenons vers "
    "vous dès que possible."
)


def annoncer_remboursement(montant: Decimal) -> str:
    euros = f"{montant:.2f}".replace(".", ",")
    return f"Bonjour, après vérification, nous vous avons remboursé {euros} €."
