"""`bazar-deployer` : crée ou met à jour l'agent sur Agent Runtime.

    uv run --extra deploy bazar-deployer [--id ID]

Les dépendances viennent de `agent/requirements-runtime.txt` (`uv export`, versions figées).
"""

import argparse
import os
from pathlib import Path

import vertexai

from agent_reclamation.agent_runtime import AgentReclamation

RACINE_AGENT = Path(__file__).resolve().parents[2]
EXIGENCES = RACINE_AGENT / "requirements-runtime.txt"
NOM = "agent-reclamation"


def main() -> None:
    parser = argparse.ArgumentParser(prog="bazar-deployer")
    parser.add_argument("--project", default=os.environ.get("GOOGLE_CLOUD_PROJECT"))
    parser.add_argument("--region", default="europe-west1")
    parser.add_argument("--modele", default="gemini-2.5-flash")
    parser.add_argument("--id", help="id de l'agent à mettre à jour ; absent = création")
    arguments = parser.parse_args()

    client = vertexai.Client(project=arguments.project, location=arguments.region)
    config = {
        "display_name": NOM,
        "description": "Comprend les messages du chat et tient une fiche par réclamation.",
        "requirements": exigences(),
        # Chemin relatif au dossier courant : le paquet est importé sous son propre nom.
        "extra_packages": ["agent_reclamation"],
        "env_vars": {"AGENT_MODELE": arguments.modele, "AGENT_PROJET": arguments.project},
        "service_account": f"{NOM}@{arguments.project}.iam.gserviceaccount.com",
        "staging_bucket": f"gs://{arguments.project}-agent-staging",
        "min_instances": 0,
        "max_instances": 1,
    }
    os.chdir(RACINE_AGENT / "src")
    if arguments.id:
        emplacement = f"projects/{arguments.project}/locations/{arguments.region}"
        nom = f"{emplacement}/reasoningEngines/{arguments.id}"
        agent = client.agent_engines.update(name=nom, agent=AgentReclamation(), config=config)
    else:
        agent = client.agent_engines.create(agent=AgentReclamation(), config=config)
    print(agent.api_resource.name)


def exigences() -> list[str]:
    lignes = (ligne.strip() for ligne in EXIGENCES.read_text(encoding="utf-8").splitlines())
    return [ligne for ligne in lignes if ligne and not ligne.startswith(("#", "-"))]
