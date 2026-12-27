#!/bin/bash
set -e
cd "$(dirname "$0")"
montage -font DejaVu-Sans -pointsize 19 -fill '#38362e' -background '#f6f3e9' \
 -label '22    Olivar y templo' planos/olivar_HD_22.png \
 -label '23    Entrada de piedra' planos/olivar_HD_23.png \
 -label '24    Sendero entre olivos' planos/olivar_HD_24.png \
 -label '25    Barranco y muralla' planos/olivar_HD_25.png \
 -label '26    Planta' planos/olivar_HD_26.png \
 -label '27    Alzado' planos/olivar_HD_27.png \
 -label '28    Vista aérea' planos/olivar_HD_28.png \
 -label '29    Sección lateral' planos/olivar_HD_29.png \
 -tile 2x4 -geometry 760x428+12+10 -quality 94 Olivar.jpg
