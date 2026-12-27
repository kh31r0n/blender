#!/bin/bash
# Montaje de los cuatro renders ortográficos sin ciudad.
set -eu
cd "$(dirname "$0")"
serif=/usr/share/fonts/truetype/stix/STIXTwoText-Medium.ttf
sans=/usr/share/fonts/truetype/lato/Lato-Bold.ttf
convert -size 2500x1640 xc:'#faf4e7' \
    -fill none -stroke '#a88454' -strokewidth 2 -draw 'rectangle 29,29 2470,1610' \
    -strokewidth 1 -draw 'rectangle 36,36 2463,1603 line 74,172 2426,172 line 74,858 2426,858 line 1250,198 1250,1545' \
    -fill '#3f2f25' -stroke none -font "$serif" -pointsize 86 -gravity NorthWest -annotate +79+54 'Templo de Jerusalén' \
    -gravity NorthEast -fill '#815f3e' -font "$sans" -pointsize 28 -kerning 4 -annotate +82+96 'ALZADOS Y PLANTA' -kerning 0 \
    -gravity NorthWest \
    \( alzados/este.png -resize 1160x609 \) -geometry +78+155 -composite \
    \( alzados/oeste.png -resize 1160x609 \) -geometry +1262+155 -composite \
    \( alzados/sur.png -resize 1160x609 \) -geometry +78+882 -composite \
    \( alzados/planta.png -resize 1160x609 \) -geometry +1262+882 -composite \
    -fill '#493525' -font "$sans" -pointsize 28 -kerning 2.6 \
    -gravity North -annotate -592+755 '01    FACHADA ORIENTAL' -annotate +592+755 '02    FACHADA OCCIDENTAL' \
    -annotate -592+1512 '03    FACHADA SUR' -annotate +592+1512 '04    PLANTA DEL RECINTO' \
    -gravity NorthWest -fill '#85613c' -pointsize 22 -annotate +2324+928 'N' \
    -draw 'polygon 2334,967 2322,1021 2334,1012 2346,1021' \
    -quality 95 Alzados_y_planta.jpg
