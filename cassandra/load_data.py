import sqlite3
import pandas as pd

# This simulates Cassandra keyspace + tables using SQLite
# In production this would use: from cassandra.cluster import Cluster
print("Setting up database (simulating Cassandra)...")

conn = sqlite3.connect('music_analytics.db')
cursor = conn.cursor()

# Same schema as Cassandra — just SQLite syntax
cursor.executescript("""
    CREATE TABLE IF NOT EXISTS tracks (
        track_id TEXT PRIMARY KEY,
        track_name TEXT,
        artists TEXT,
        album_name TEXT,
        popularity INTEGER,
        duration_ms INTEGER,
        explicit INTEGER,
        danceability REAL,
        energy REAL,
        key INTEGER,
        loudness REAL,
        mode INTEGER,
        speechiness REAL,
        acousticness REAL,
        instrumentalness REAL,
        liveness REAL,
        valence REAL,
        tempo REAL,
        time_signature INTEGER,
        track_genre TEXT
    );

    CREATE TABLE IF NOT EXISTS genre_stats (
        genre TEXT PRIMARY KEY,
        avg_popularity REAL,
        avg_danceability REAL,
        avg_energy REAL,
        avg_valence REAL,
        track_count INTEGER
    );

    CREATE TABLE IF NOT EXISTS mood_stats (
        mood TEXT PRIMARY KEY,
        track_count INTEGER,
        avg_popularity REAL
    );

    CREATE TABLE IF NOT EXISTS top_artists (
        artist TEXT PRIMARY KEY,
        avg_popularity REAL,
        track_count INTEGER
    );
""")

df = pd.read_csv('../dataset.csv').fillna(0)
print(f"Loaded {len(df)} rows from CSV")

# Insert tracks
print("Inserting tracks (takes 1-2 mins)...")
tracks_data = []
for _, row in df.iterrows():
    tracks_data.append((
        str(row['track_id']), str(row['track_name']), str(row['artists']),
        str(row['album_name']), int(row['popularity']), int(row['duration_ms']),
        int(bool(row['explicit'])), float(row['danceability']), float(row['energy']),
        int(row['key']), float(row['loudness']), int(row['mode']),
        float(row['speechiness']), float(row['acousticness']), float(row['instrumentalness']),
        float(row['liveness']), float(row['valence']), float(row['tempo']),
        int(row['time_signature']), str(row['track_genre'])
    ))

cursor.executemany("""
    INSERT OR REPLACE INTO tracks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
""", tracks_data)
print("Tracks done!")

# Insert genre stats
print("Inserting genre stats...")
genre_stats = df.groupby('track_genre').agg(
    avg_popularity=('popularity','mean'),
    avg_danceability=('danceability','mean'),
    avg_energy=('energy','mean'),
    avg_valence=('valence','mean'),
    track_count=('popularity','count')
).reset_index()

cursor.executemany("""
    INSERT OR REPLACE INTO genre_stats VALUES (?,?,?,?,?,?)
""", [(str(r['track_genre']), round(float(r['avg_popularity']),2),
       round(float(r['avg_danceability']),3), round(float(r['avg_energy']),3),
       round(float(r['avg_valence']),3), int(r['track_count']))
      for _, r in genre_stats.iterrows()])
print("Genre stats done!")

# Insert mood stats
def get_mood(row):
    if row['valence'] > 0.5 and row['energy'] > 0.5:   return 'Happy/Energetic'
    elif row['valence'] > 0.5:                           return 'Happy/Calm'
    elif row['energy'] > 0.5:                            return 'Angry/Intense'
    else:                                                return 'Sad/Melancholic'

df['mood'] = df.apply(get_mood, axis=1)
mood_stats = df.groupby('mood').agg(
    track_count=('popularity','count'),
    avg_popularity=('popularity','mean')
).reset_index()

cursor.executemany("INSERT OR REPLACE INTO mood_stats VALUES (?,?,?)",
    [(r['mood'], int(r['track_count']), round(float(r['avg_popularity']),2))
     for _, r in mood_stats.iterrows()])
print("Mood stats done!")

# Insert artist stats
df['artist'] = df['artists'].str.split(';').str[0].str.strip()
artist_stats = df.groupby('artist').agg(
    avg_popularity=('popularity','mean'),
    track_count=('popularity','count')
).reset_index()

cursor.executemany("INSERT OR REPLACE INTO top_artists VALUES (?,?,?)",
    [(r['artist'], round(float(r['avg_popularity']),2), int(r['track_count']))
     for _, r in artist_stats.iterrows()])
print("Artist stats done!")

conn.commit()
conn.close()
print("\nALL DATA LOADED SUCCESSFULLY into music_analytics.db")
print("This simulates Apache Cassandra's distributed key-value store")