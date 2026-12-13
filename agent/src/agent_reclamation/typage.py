"""Types partagés. `JsonObject` : seulement aux frontières (Pub/Sub, Firestore, HTTP) et pour les
mises à jour partielles de l'état renvoyées par les nœuds."""

from typing import Any

JsonObject = dict[str, Any]
