#!/usr/bin/env bash
# publicar_kontari.sh <etiqueta>     por ejemplo, cuentos-20270110-01
#
# Kontari con los cuentos de este equipo: la imagen que está en producción más los archivos de los cuentos, del
# agente y de la portada. No publica otros cambios del repositorio. La revisión queda sin visitas, en la dirección
# de la etiqueta «cuentos»; al final escribe la orden para abrirla. Con SOLO_IMAGEN=1 construye y no sube nada.
set -euo pipefail
P=vervux-platform-prod; Z=us-central1; S=vida-en-colores; N=${1:?Falta la etiqueta}; R=$Z-docker.pkg.dev/$P/vervux-prod-images/$S; K=$HOME/vervux-campus-kontari; V=$K/services/agents/src/agents/vida; W=$K/web/vida
viva=$(gcloud run services describe $S --project $P --region $Z --format=json | python3 -I -c 'import json,sys; print(next(t["revisionName"] for t in json.load(sys.stdin)["status"]["traffic"] if t.get("percent") == 100))')
base=$(gcloud run revisions describe "$viva" --project $P --region $Z --format="value(status.imageDigest)"); echo "Sobre $viva"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; mkdir -p "$T"/vida/{fonts,plantillas,agente} "$T/web/en"
cp "$V"/{api,billing,plans,settings,memoir,cuentos,cuentos_datos,cuentos_gigantes,cuentos_mayores,cuentos_sitio}.py "$T/vida/"; cp "$V"/agente/*.py "$T/vida/agente/"; cp "$V"/plantillas/cuento{,_doble}.typ "$T/vida/plantillas/"
cp "$V"/fonts/Kontari{Alegreya,Fabula,Fraunces,Grabado,Hojas,Literata,Mali,Pincel,Redonda}-*.ttf "$V/fonts/OFL-cuentos.txt" "$T/vida/fonts/"
cp -r "$W/cuentos" "$W/fonts" "$W/"{sitemap.xml,privacidad.html,privacy.html,index.html,app.js,style.css} "$T/web/"; cp "$W/en/index.html" "$T/web/en/"; cp -r "$W/en/stories" "$T/web/en/"; chmod -R a+rX "$T"
cp "$K/services/agents/"{pyproject.toml,uv.lock} "$T/"
printf '%s\n' "FROM $base" "USER root" "COPY pyproject.toml uv.lock /app/" "RUN uv sync --frozen --no-dev" "USER nobody" "COPY vida/ /app/src/agents/vida/" "COPY web/ /app/web/vida/" > "$T/Dockerfile"
docker build -q -t "$R:$N" "$T"; [[ -z ${SOLO_IMAGEN:-} ]] || exit 0
docker push -q "$R:$N"; gcloud run deploy $S --project $P --region $Z --image "$R:$N" --revision-suffix "$N" --no-traffic --tag cuentos --quiet
echo; echo "Para abrirla:   gcloud run services update-traffic $S --project $P --region $Z --to-revisions $S-$N=100"
echo "Para volver:    gcloud run services update-traffic $S --project $P --region $Z --to-revisions $viva=100"
