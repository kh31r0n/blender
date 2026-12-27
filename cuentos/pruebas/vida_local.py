"""Kontari en modo demo, conectado al agente local en vez de al de producción."""
import os, sys
sys.path.insert(0, os.environ["KONTARI"] + "/src")
from agents.vida import memoir
async def _local(): return "local"
if os.getenv("KONTARI_AGENT_URL"): memoir._bearer = _local
from agents.vida.api import app
