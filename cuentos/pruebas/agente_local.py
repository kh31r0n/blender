"""El agente de cuentos real (Gemini, texto y voces) en este equipo, sin la verificación entre servicios. Solo para probar: escucha en 127.0.0.1."""
import os, sys
sys.path.insert(0, os.environ["AGENTE"])
from fastapi import FastAPI
from src.auth.service_auth import verify_service_caller
from src.kontari.api import router
app = FastAPI(); app.include_router(router); app.dependency_overrides[verify_service_caller] = lambda: None
