#!/usr/bin/env bash
# Lámina de los planos del decorado, tomada de las salidas de Blender.
set -euo pipefail
cd "$(dirname "$0")"
letra=/usr/share/fonts/truetype/lato/Lato-Medium.ttf
titulos=("El Lugar Santo" "Las siete lámparas" "Tras el velo" "Los doce panes" "Sala del consejo" "Cámara del tesoro" "Arca de la ofrenda" "Sala del fuego" "Panadería" "Cisterna" "Pozo y pilas" "Músicos levitas" "Vestuario" "Instrumentos" "Pórtico de Salomón" "Altar del incienso")
hoja="$(mktemp -d)"
fondo='#211e27'
for n in {6..21}
do
    printf -v numero "%02d" "$n"
    convert "planos/toma_$numero.png" -resize 592x333 -background "$fondo" -gravity north -extent 592x388 \
        -gravity southwest -font "$letra" -pointsize 23 -fill '#edbd74' -annotate +2+16 "$numero" \
        -fill '#f9edda' -annotate +49+16 "${titulos[n-6]}" "$hoja/$numero.miff"
done
montage "$hoja"/*.miff -tile 4x4 -geometry +10+7 -background "$fondo" "$hoja/cuerpo.miff"
convert "$hoja/cuerpo.miff" -bordercolor "$fondo" -border 32x26 -background "$fondo" -gravity north -splice 0x94 \
    -gravity northwest -font /usr/share/fonts/truetype/lato/Lato-Semibold.ttf -pointsize 47 -fill '#fae8c9' \
    -annotate +40+33 "Templo de Jerusalén" -gravity northeast -pointsize 24 -fill '#edbd74' \
    -annotate +44+46 "INTERIORES    /    PLANOS  06 – 21" -quality 94 Interiores.jpg

