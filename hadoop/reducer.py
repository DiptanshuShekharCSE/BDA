#!/usr/bin/env python3
import sys

current_genre = None
total_pop = 0
total_dance = 0
total_energy = 0
total_valence = 0
count = 0

for line in sys.stdin:
    line = line.strip()
    parts = line.split('\t')
    if len(parts) != 5:
        continue

    genre = parts[0]
    try:
        pop    = float(parts[1])
        dance  = float(parts[2])
        energy = float(parts[3])
        valence= float(parts[4])
    except:
        continue

    if current_genre == genre:
        total_pop    += pop
        total_dance  += dance
        total_energy += energy
        total_valence+= valence
        count += 1
    else:
        if current_genre is not None:
            print(f"{current_genre}\t{round(total_pop/count,2)}\t{round(total_dance/count,3)}\t{round(total_energy/count,3)}\t{round(total_valence/count,3)}\t{count}")
        current_genre = genre
        total_pop    = pop
        total_dance  = dance
        total_energy = energy
        total_valence= valence
        count = 1

if current_genre is not None:
    print(f"{current_genre}\t{round(total_pop/count,2)}\t{round(total_dance/count,3)}\t{round(total_energy/count,3)}\t{round(total_valence/count,3)}\t{count}")