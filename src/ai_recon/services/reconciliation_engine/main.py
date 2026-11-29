from ai_recon.shared.health import create_health_app

# Deterministic evaluation will be implemented in a separate workstream.
app = create_health_app("reconciliation-engine")
