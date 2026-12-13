from agent_reclamation.agent_runtime import AgentReclamation


def test_verifier_ne_lit_rien_et_donne_les_reglages(monkeypatch) -> None:
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "418465047217")
    monkeypatch.setenv("AGENT_PROJET", "metal-calculus-508111-p8")
    agent = AgentReclamation()
    agent.set_up()

    assert agent.verifier() == {
        "pret": True,
        "projet": "metal-calculus-508111-p8",
        "modele": "gemini-2.5-flash",
        "abonnement": "projects/metal-calculus-508111-p8/subscriptions/sub_chat",
    }
    assert agent.register_operations() == {"": ["query", "verifier"]}


def test_exigences_sans_commentaires() -> None:
    from agent_reclamation.deploiement import exigences

    lues = exigences()

    assert lues
    assert all("==" in ligne and "#" not in ligne for ligne in lues)
