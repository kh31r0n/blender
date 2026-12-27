#!/usr/bin/env bash
# Todo el servicio de cuentos en este equipo: http://127.0.0.1:8768/cuentos/  (Ctrl+C lo cierra)
#   ./local.sh            demo: cuento de ejemplo, voces en silencio, sin coste
#   ./local.sh --real     agente real: texto y voces de Gemini (~0,05-0,10 USD por cuento)
#   PUERTO=8778 ./local.sh  en otro puerto, para probar sin tocar el que ya está abierto
#   ./local.sh --sin-gpu  no arranca el trabajador de render: el cuento se queda con la biblioteca
set -eu
PUERTO=${PUERTO:-8768}; AG=$((PUERTO - 1))
AQUI=$(cd "$(dirname "$0")" && pwd); export AGENTE=${AGENTE:-$HOME/Android/projects/workspace/yorchio/yorchio-agent-kontari} KONTARI=${KONTARI:-$HOME/vervux-campus-kontari/services/agents}
export VIDA_DEMO=1 AGENTS_LLM=fake AGENTS_DATA_DIR=${DATOS:-${TMPDIR:-/tmp}/kontari-cuentos-local} KONTARI_CUENTOS_BIBLIOTECA_DIR=$AQUI/../biblioteca KONTARI_RENDER_KEY=local KONTARI_CUENTOS_PER_DAY=99 KONTARI_CUENTOS_PER_IP_DAY=999
mkdir -p "$AGENTS_DATA_DIR"; trap 'kill $(jobs -p) 2>/dev/null' EXIT
case " $* " in *" --real "*)
  (cd "$AGENTE" && DATABASE_URL=postgresql://x:x@127.0.0.1:1/x SERPER_API_KEY=local SERVICE_AUTH_AUDIENCE= ALLOW_SHARED_SECRET_AUTH=true exec .venv/bin/python -m uvicorn agente_local:app --app-dir "$AQUI" --host 127.0.0.1 --port $AG --log-level warning) &
  export KONTARI_AGENT_URL=http://127.0.0.1:$AG/kontari;;
esac
case " $* " in *" --sin-gpu "*) ;; *) (sleep 6; exec python3 "$AQUI/../trabajador.py" --url http://127.0.0.1:$PUERTO --calidad gratis --cada 4) & (sleep 6; exec python3 "$AQUI/../trabajador.py" --url http://127.0.0.1:$PUERTO --calidad hd --cada 9) &;; esac
cd "$KONTARI" && .venv/bin/python -m uvicorn vida_local:app --app-dir "$AQUI" --host 127.0.0.1 --port $PUERTO --no-access-log --log-level warning &
echo "Cuentos en http://127.0.0.1:$PUERTO/cuentos/"; wait
