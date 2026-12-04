from fastapi import APIRouter

from ai_recon.services.ingestion_gateway.routes.documents import router as documents_router

router = APIRouter()
router.include_router(documents_router)
