#!/usr/bin/env python3
import sys
import csv

reader = csv.reader(sys.stdin)
for row in reader:
    try:
        if row[0] == '' or row[0] == 'Unnamed: 0' or row[0] == '0':
            if not row[5].lstrip('-').isdigit():
                continue
        genre    = row[20].strip()
        popularity = row[5].strip()
        danceability = row[7].strip()
        energy   = row[8].strip()
        valence  = row[17].strip()
        if genre and popularity:
            print(f"{genre}\t{popularity}\t{danceability}\t{energy}\t{valence}")
    except:
        continue