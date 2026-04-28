CREATE KEYSPACE IF NOT EXISTS music_analytics
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

USE music_analytics;

CREATE TABLE IF NOT EXISTS tracks (
    track_id TEXT PRIMARY KEY,
    track_name TEXT,
    artists TEXT,
    album_name TEXT,
    popularity INT,
    duration_ms INT,
    explicit BOOLEAN,
    danceability FLOAT,
    energy FLOAT,
    key INT,
    loudness FLOAT,
    mode INT,
    speechiness FLOAT,
    acousticness FLOAT,
    instrumentalness FLOAT,
    liveness FLOAT,
    valence FLOAT,
    tempo FLOAT,
    time_signature INT,
    track_genre TEXT
);

CREATE TABLE IF NOT EXISTS genre_stats (
    genre TEXT PRIMARY KEY,
    avg_popularity FLOAT,
    avg_danceability FLOAT,
    avg_energy FLOAT,
    avg_valence FLOAT,
    track_count INT
);

CREATE TABLE IF NOT EXISTS mood_stats (
    mood TEXT PRIMARY KEY,
    track_count INT,
    avg_popularity FLOAT
);

CREATE TABLE IF NOT EXISTS top_artists (
    artist TEXT PRIMARY KEY,
    avg_popularity FLOAT,
    track_count INT
);