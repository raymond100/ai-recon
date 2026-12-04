from ai_recon.shared.health import create_health_app

# Event consumption and extraction are intentionally not implemented in this scaffold.
app = create_health_app("extraction-worker")
