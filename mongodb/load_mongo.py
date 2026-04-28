from pymongo import MongoClient
import pandas as pd
import json

print("Connecting to MongoDB...")
client = MongoClient('mongodb://localhost:27017/')
db = client['music_analytics']
print("Connected to MongoDB!")

df = pd.read_csv('../dataset.csv').fillna(0)
print(f"Dataset loaded: {len(df)} rows")

# =============================================
# COLLECTION 1 — Raw Tracks
# =============================================
print("\nInserting tracks into MongoDB...")
tracks_col = db['tracks']
tracks_col.drop()

tracks_data = []
for _, row in df.iterrows():
    tracks_data.append({
        'track_id': str(row['track_id']),
        'track_name': str(row['track_name']),
        'artists': str(row['artists']),
        'album_name': str(row['album_name']),
        'popularity': int(row['popularity']),
        'duration_ms': int(row['duration_ms']),
        'explicit': bool(row['explicit']),
        'danceability': float(row['danceability']),
        'energy': float(row['energy']),
        'key': int(row['key']),
        'loudness': float(row['loudness']),
        'mode': int(row['mode']),
        'speechiness': float(row['speechiness']),
        'acousticness': float(row['acousticness']),
        'instrumentalness': float(row['instrumentalness']),
        'liveness': float(row['liveness']),
        'valence': float(row['valence']),
        'tempo': float(row['tempo']),
        'time_signature': int(row['time_signature']),
        'track_genre': str(row['track_genre'])
    })

# Insert in batches of 1000
batch_size = 1000
for i in range(0, len(tracks_data), batch_size):
    tracks_col.insert_many(tracks_data[i:i+batch_size])
    print(f"  Inserted {min(i+batch_size, len(tracks_data))} / {len(tracks_data)} tracks...")

print("Tracks inserted!")

# =============================================
# COLLECTION 2 — Genre Stats
# =============================================
print("\nInserting genre stats...")
genre_col = db['genre_stats']
genre_col.drop()

genre_stats = df.groupby('track_genre').agg(
    avg_popularity=('popularity', 'mean'),
    avg_danceability=('danceability', 'mean'),
    avg_energy=('energy', 'mean'),
    avg_valence=('valence', 'mean'),
    track_count=('popularity', 'count')
).reset_index()

genre_docs = []
for _, row in genre_stats.iterrows():
    genre_docs.append({
        'genre': str(row['track_genre']),
        'avg_popularity': round(float(row['avg_popularity']), 2),
        'avg_danceability': round(float(row['avg_danceability']), 3),
        'avg_energy': round(float(row['avg_energy']), 3),
        'avg_valence': round(float(row['avg_valence']), 3),
        'track_count': int(row['track_count'])
    })

genre_col.insert_many(genre_docs)
print(f"Inserted {len(genre_docs)} genre documents!")

# =============================================
# COLLECTION 3 — Mood Stats
# =============================================
print("\nInserting mood stats...")
mood_col = db['mood_stats']
mood_col.drop()

def get_mood(row):
    if row['valence'] > 0.5 and row['energy'] > 0.5:
        return 'Happy/Energetic'
    elif row['valence'] > 0.5 and row['energy'] <= 0.5:
        return 'Happy/Calm'
    elif row['valence'] <= 0.5 and row['energy'] > 0.5:
        return 'Angry/Intense'
    else:
        return 'Sad/Melancholic'

df['mood'] = df.apply(get_mood, axis=1)
mood_stats = df.groupby('mood').agg(
    track_count=('popularity', 'count'),
    avg_popularity=('popularity', 'mean')
).reset_index()

mood_docs = []
for _, row in mood_stats.iterrows():
    mood_docs.append({
        'mood': str(row['mood']),
        'track_count': int(row['track_count']),
        'avg_popularity': round(float(row['avg_popularity']), 2)
    })

mood_col.insert_many(mood_docs)
print(f"Inserted {len(mood_docs)} mood documents!")

# =============================================
# COLLECTION 4 — Top Artists
# =============================================
print("\nInserting artist stats...")
artist_col = db['top_artists']
artist_col.drop()

df['primary_artist'] = df['artists'].str.split(';').str[0].str.strip()
artist_stats = df.groupby('primary_artist').agg(
    avg_popularity=('popularity', 'mean'),
    track_count=('popularity', 'count')
).reset_index()

artist_docs = []
for _, row in artist_stats.iterrows():
    artist_docs.append({
        'artist': str(row['primary_artist']),
        'avg_popularity': round(float(row['avg_popularity']), 2),
        'track_count': int(row['track_count'])
    })

artist_col.insert_many(artist_docs)
print(f"Inserted {len(artist_docs)} artist documents!")

# =============================================
# COLLECTION 5 — Spark Results Summary
# =============================================
print("\nInserting Spark analysis summary...")
spark_col = db['spark_results']
spark_col.drop()

import os
spark_folder = '../spark_results'
if os.path.exists(spark_folder):
    for filename in os.listdir(spark_folder):
        if filename.endswith('.csv'):
            analysis_name = filename.replace('.csv', '')
            data = pd.read_csv(
                os.path.join(spark_folder, filename)
            ).to_dict('records')
            spark_col.insert_one({
                'analysis_name': analysis_name,
                'data': data,
                'row_count': len(data)
            })
            print(f"  Stored Spark result: {analysis_name}")

print("\nCreating indexes for fast queries...")
db['tracks'].create_index('track_genre')
db['tracks'].create_index('popularity')
db['tracks'].create_index('artists')
db['genre_stats'].create_index('genre')
db['genre_stats'].create_index([('avg_popularity', -1)])
print("Indexes created!")

print("\n" + "="*50)
print("ALL DATA LOADED INTO MONGODB SUCCESSFULLY!")
print(f"Collections created: {db.list_collection_names()}")
print("="*50)

client.close()