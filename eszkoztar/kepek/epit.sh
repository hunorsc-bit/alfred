#!/bin/sh
# A felület 3D-képeinek újraszámolása. Kell hozzá: gcc, python3 numpy, opencv-python, pillow.
# Használat: ./epit.sh KIMENET [proba]   (a "proba" kicsi, gyors képeket készít)
set -e
ITT=$(cd "$(dirname "$0")" && pwd); KI=${1:?add meg a kimeneti mappát}; mkdir -p "$KI"; KI=$(cd "$KI" && pwd); cd "$KI"
for n in lyuk ferro feny kaptar sisak; do gcc -O3 -march=native -ffast-math -fopenmp -I"$ITT" "$ITT/$n.c" -o "$n" -lm; done
if [ "$2" = proba ]; then
  ./ferro 160 160 4 1 0.5 0.5 2.8 | python3 "$ITT/utan4.py" 160 160 mag 12
  python3 "$ITT/sisak.py" 150 170 1 2.75 -0.12 sisak
else
  ./ferro 800 800 60 2 0.5 0.5 2.8 | python3 "$ITT/utan4.py" 800 800 mag 12                     # a kezdőlap fémmagja
  python3 "$ITT/sisak.py" 1200 1358 3 2.75 -0.12 sisak                                              # az Alfréd központ sisakja
  ./lyuk 1280 800 48 3 0.71 0.43 0.73 0.13 -0.16 | python3 "$ITT/utan.py" 1280 800 lyuk 11 1.0 0.5   # 1. minta
  ./kaptar 1280 800 40 2 0.52 0.50 0.60 0.72 0.18 23 | python3 "$ITT/utan.py" 1280 800 hatszog 10 1.0 0.75  # 4. minta
fi
ls -la "$KI"
