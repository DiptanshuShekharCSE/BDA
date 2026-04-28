from flask import Flask, jsonify, request
from flask_cors import CORS
from pymongo import MongoClient
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import os

app = Flask(__name__)
CORS(app)

# Connect to MongoDB
print("Connecting to MongoDB...")
client = MongoClient('mongodb://localhost:27017/')
db = client['music_analytics']
print("Connected to MongoDB!")

# Train ML model
print("Training Random Forest model...")
df = pd.read_csv('../dataset.csv').fillna(0)
FEATURES = ['danceability', 'energy', 'valence', 'acousticness',
            'instrumentalness', 'speechiness', 'liveness', 'tempo', 'loudness']
df['popular'] = (df['popularity'] >= 50).astype(int)
X = df[FEATURES]
y = df['popular']
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42)
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)
accuracy = round(model.score(X_test, y_test) * 100, 2)
print(f"Model ready! Accuracy: {accuracy}%")


@app.route('/api/overview')
def overview():
    return jsonify({
        'total_tracks': len(df),
        'avg_popularity': round(float(df['popularity'].mean()), 2),
        'explicit_pct': round(float(df['explicit'].sum() / len(df) * 100), 2),
        'total_genres': int(df['track_genre'].nunique()),
        'major_pct': round(float((df['mode'] == 1).sum() / len(df) * 100), 2),
        'model_accuracy': accuracy
    })


@app.route('/api/genres')
def genres():
    result = list(db['genre_stats'].find(
        {}, {'_id': 0}
    ).sort('avg_popularity', -1))
    return jsonify(result)


@app.route('/api/mood')
def mood():
    result = list(db['mood_stats'].find({}, {'_id': 0}))
    return jsonify(result)


@app.route('/api/top-tracks')
def top_tracks():
    top = df.nlargest(20, 'popularity')[[
        'track_name', 'artists', 'popularity',
        'track_genre', 'danceability', 'energy', 'valence'
    ]].to_dict('records')
    return jsonify(top)


@app.route('/api/top-artists')
def top_artists():
    result = list(db['top_artists'].find(
        {}, {'_id': 0}
    ).sort('avg_popularity', -1).limit(20))
    return jsonify(result)


@app.route('/api/duration-distribution')
def duration_dist():
    d = df.copy()
    d['dur_min'] = d['duration_ms'] / 60000
    bins = [0, 2, 3, 4, 5, 7, 10, 100]
    labels = ['<2 min', '2-3 min', '3-4 min',
              '4-5 min', '5-7 min', '7-10 min', '>10 min']
    d['bucket'] = pd.cut(d['dur_min'], bins=bins, labels=labels)
    counts = d['bucket'].value_counts().sort_index()
    return jsonify({
        'labels': labels,
        'counts': [int(counts.get(l, 0)) for l in labels]
    })


@app.route('/api/key-distribution')
def key_dist():
    key_names = {
        -1: 'None', 0: 'C', 1: 'C#', 2: 'D', 3: 'D#',
        4: 'E', 5: 'F', 6: 'F#', 7: 'G', 8: 'G#',
        9: 'A', 10: 'A#', 11: 'B'
    }
    dist = df['key'].map(key_names).value_counts().to_dict()
    return jsonify(dist)


@app.route('/api/correlation')
def correlation():
    corr = df[FEATURES + ['popularity']].corr()[
        'popularity'].drop('popularity').round(3).to_dict()
    return jsonify(corr)


@app.route('/api/scatter-sample')
def scatter():
    sample = df.sample(600, random_state=42)[[
        'valence', 'energy', 'popularity', 'track_genre'
    ]].to_dict('records')
    return jsonify(sample)


@app.route('/api/predict', methods=['POST'])
def predict():
    data = request.get_json()
    values = [[float(data.get(f, 0)) for f in FEATURES]]
    prediction = model.predict(values)[0]
    probability = model.predict_proba(values)[0]
    return jsonify({
        'prediction': 'Popular' if prediction == 1 else 'Not Popular',
        'popularity_score': round(float(probability[1]) * 100, 1),
        'confidence': round(float(max(probability)) * 100, 1)
    })


@app.route('/api/feature-importance')
def feature_importance():
    imp = dict(zip(FEATURES, [
        round(float(x) * 100, 2) for x in model.feature_importances_
    ]))
    return jsonify(imp)


@app.route('/api/spark-results')
def spark_results():
    results = list(db['spark_results'].find({}, {'_id': 0}))
    return jsonify(results)


@app.route('/api/mongo-search')
def mongo_search():
    genre = request.args.get('genre', '')
    min_pop = int(request.args.get('min_popularity', 0))
    query = {}
    if genre:
        query['track_genre'] = genre
    if min_pop > 0:
        query['popularity'] = {'$gte': min_pop}
    results = list(db['tracks'].find(
        query,
        {'_id': 0, 'track_name': 1, 'artists': 1,
         'popularity': 1, 'track_genre': 1}
    ).sort('popularity', -1).limit(20))
    return jsonify(results)


if __name__ == '__main__':
    app.run(debug=True, port=5000)