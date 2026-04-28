const API = 'http://127.0.0.1:5000/api';

// Navigation
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(btn.dataset.page).classList.add('active');
  });
});

const COLORS = ['#a78bfa','#34d399','#f472b6','#60a5fa','#fb923c','#facc15','#4ade80','#38bdf8','#c084fc','#f87171'];

function makeChart(id, type, labels, datasets, options={}) {
  const ctx = document.getElementById(id);
  if (!ctx) return;
  if (ctx._chartInstance) ctx._chartInstance.destroy();
  ctx._chartInstance = new Chart(ctx, {
    type,
    data: { labels, datasets },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: '#94a3b8', font: { size: 12 } } } },
      scales: type !== 'pie' && type !== 'doughnut' && type !== 'radar' ? {
        x: { ticks: { color: '#64748b' }, grid: { color: '#1e2235' } },
        y: { ticks: { color: '#64748b' }, grid: { color: '#1e2235' } }
      } : {},
      ...options
    }
  });
}

// ---- OVERVIEW ----
async function loadOverview() {
  const [ov, genres, artists] = await Promise.all([
    fetch(`${API}/overview`).then(r => r.json()),
    fetch(`${API}/genres`).then(r => r.json()),
    fetch(`${API}/top-artists`).then(r => r.json())
  ]);
  document.getElementById('overview-cards').innerHTML = `
    <div class="card"><div class="label">Total Tracks</div><div class="value">${ov.total_tracks.toLocaleString()}</div><div class="sub">across ${ov.total_genres} genres</div></div>
    <div class="card"><div class="label">Avg Popularity</div><div class="value">${ov.avg_popularity}</div><div class="sub">out of 100</div></div>
    <div class="card"><div class="label">Explicit Tracks</div><div class="value">${ov.explicit_pct}%</div><div class="sub">of total</div></div>
    <div class="card"><div class="label">Major Key Songs</div><div class="value">${ov.major_pct}%</div><div class="sub">vs minor</div></div>
    <div class="card"><div class="label">ML Accuracy</div><div class="value">${ov.model_accuracy}%</div><div class="sub">Random Forest</div></div>
  `;
  const top10g = genres.slice(0, 10);
  makeChart('overviewGenreChart', 'bar',
    top10g.map(g => g.genre),
    [{ label: 'Avg Popularity', data: top10g.map(g => g.avg_popularity), backgroundColor: COLORS }]
  );
  const top10a = artists.slice(0, 10);
  makeChart('overviewArtistChart', 'bar',
    top10a.map(a => a.artist),
    [{ label: 'Avg Popularity', data: top10a.map(a => a.avg_popularity), backgroundColor: '#34d399' }]
  );
}

// ---- GENRES ----
async function loadGenres() {
  const genres = await fetch(`${API}/genres`).then(r => r.json());
  makeChart('allGenresChart', 'bar',
    genres.map(g => g.genre),
    [{ label: 'Avg Popularity (Hadoop MapReduce Output)', data: genres.map(g => g.avg_popularity), backgroundColor: '#a78bfa' }],
    { indexAxis: 'y', plugins: { legend: { display: false } }, scales: { x: { ticks: { color: '#64748b' }, grid: { color: '#1e2235' } }, y: { ticks: { color: '#64748b', font: { size: 10 } }, grid: { color: '#1e2235' } } } }
  );
  const top10 = genres.slice(0, 10);
  makeChart('radarChart', 'radar',
    ['Popularity','Danceability','Energy','Valence'],
    top10.map((g, i) => ({
      label: g.genre,
      data: [g.avg_popularity / 100, g.avg_danceability, g.avg_energy, g.avg_valence],
      borderColor: COLORS[i], backgroundColor: COLORS[i] + '22', pointBackgroundColor: COLORS[i]
    })),
    { scales: { r: { ticks: { color: '#64748b', backdropColor: 'transparent' }, grid: { color: '#2d3148' }, pointLabels: { color: '#94a3b8' } } } }
  );
  makeChart('genreDanceChart', 'scatter',
    null,
    [{ label: 'Genre', data: top10.map(g => ({ x: g.avg_danceability, y: g.avg_popularity })),
       backgroundColor: COLORS, pointRadius: 8 }]
  );
}

// ---- MOOD ----
async function loadMood() {
  const [moods, corr, scatter] = await Promise.all([
    fetch(`${API}/mood`).then(r => r.json()),
    fetch(`${API}/correlation`).then(r => r.json()),
    fetch(`${API}/scatter-sample`).then(r => r.json())
  ]);
  makeChart('moodPieChart', 'doughnut',
    moods.map(m => m.mood),
    [{ data: moods.map(m => m.track_count), backgroundColor: ['#a78bfa','#f472b6','#34d399','#60a5fa'] }]
  );
  makeChart('moodPopChart', 'bar',
    moods.map(m => m.mood),
    [{ label: 'Avg Popularity', data: moods.map(m => m.avg_popularity),
       backgroundColor: ['#a78bfa','#f472b6','#34d399','#60a5fa'] }]
  );
  const corrKeys = Object.keys(corr);
  const corrVals = Object.values(corr);
  makeChart('corrChart', 'bar',
    corrKeys,
    [{ label: 'Correlation with Popularity', data: corrVals,
       backgroundColor: corrVals.map(v => v >= 0 ? '#34d399' : '#f87171') }]
  );
  const moodColor = { 'Happy/Energetic': '#a78bfa', 'Happy/Calm': '#34d399', 'Angry/Intense': '#f87171', 'Sad/Melancholic': '#60a5fa' };
  const grouped = {};
  scatter.forEach(t => {
    const mood = t.energy > 0.5 && t.valence > 0.5 ? 'Happy/Energetic' :
                 t.energy <= 0.5 && t.valence > 0.5 ? 'Happy/Calm' :
                 t.energy > 0.5 && t.valence <= 0.5 ? 'Angry/Intense' : 'Sad/Melancholic';
    if (!grouped[mood]) grouped[mood] = [];
    grouped[mood].push({ x: t.valence, y: t.energy });
  });
  makeChart('scatterChart', 'scatter', null,
    Object.entries(grouped).map(([mood, pts]) => ({
      label: mood, data: pts, backgroundColor: moodColor[mood] + '99', pointRadius: 4
    }))
  );
}

// ---- PATTERNS ----
async function loadPatterns() {
  const [dur, keys] = await Promise.all([
    fetch(`${API}/duration-distribution`).then(r => r.json()),
    fetch(`${API}/key-distribution`).then(r => r.json())
  ]);
  makeChart('durChart', 'bar', dur.labels,
    [{ label: 'Track Count', data: dur.counts, backgroundColor: '#60a5fa' }]
  );
  const keyEntries = Object.entries(keys).sort((a, b) => b[1] - a[1]);
  makeChart('keyChart', 'bar', keyEntries.map(k => k[0]),
    [{ label: 'Tracks', data: keyEntries.map(k => k[1]), backgroundColor: '#f472b6' }]
  );
  makeChart('modeChart', 'doughnut', ['Major', 'Minor'],
    [{ data: [72681, 41319], backgroundColor: ['#a78bfa', '#34d399'] }]
  );
  makeChart('explicitChart', 'bar', ['Non-Explicit', 'Explicit'],
    [{ label: 'Avg Popularity', data: [32.94, 36.45], backgroundColor: ['#60a5fa', '#f87171'] }]
  );
}

// ---- PREDICTOR ----
const SLIDER_CONFIG = [
  { key: 'danceability', label: 'Danceability', min: 0, max: 1, step: 0.01, default: 0.6 },
  { key: 'energy',       label: 'Energy',       min: 0, max: 1, step: 0.01, default: 0.6 },
  { key: 'valence',      label: 'Valence (happiness)', min: 0, max: 1, step: 0.01, default: 0.5 },
  { key: 'acousticness', label: 'Acousticness', min: 0, max: 1, step: 0.01, default: 0.3 },
  { key: 'speechiness',  label: 'Speechiness',  min: 0, max: 1, step: 0.01, default: 0.05 },
  { key: 'instrumentalness', label: 'Instrumentalness', min: 0, max: 1, step: 0.01, default: 0.0 },
  { key: 'liveness',     label: 'Liveness',     min: 0, max: 1, step: 0.01, default: 0.1 },
  { key: 'tempo',        label: 'Tempo (BPM)',   min: 50, max: 220, step: 1, default: 120 },
  { key: 'loudness',     label: 'Loudness (dB)', min: -40, max: 0, step: 0.5, default: -6 }
];

function buildSliders() {
  const container = document.getElementById('sliders');
  container.innerHTML = SLIDER_CONFIG.map(s => `
    <div class="slider-item">
      <label>${s.label} <span id="val-${s.key}">${s.default}</span></label>
      <input type="range" id="slider-${s.key}" min="${s.min}" max="${s.max}" step="${s.step}" value="${s.default}"
        oninput="document.getElementById('val-${s.key}').textContent=parseFloat(this.value).toFixed(s.key==='tempo'?0:2)">
    </div>
  `).join('');
}

async function runPrediction() {
  const data = {};
  SLIDER_CONFIG.forEach(s => { data[s.key] = parseFloat(document.getElementById(`slider-${s.key}`).value); });
  const res = await fetch(`${API}/predict`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }).then(r => r.json());
  document.getElementById('result-icon').textContent = res.prediction === 'Popular' ? '🔥' : '😐';
  document.getElementById('result-score').textContent = res.popularity_score + '%';
  document.getElementById('result-label').textContent = res.prediction;
  document.getElementById('result-conf').textContent = `Confidence: ${res.confidence}%`;
}

async function loadImportance() {
  const imp = await fetch(`${API}/feature-importance`).then(r => r.json());
  const sorted = Object.entries(imp).sort((a, b) => b[1] - a[1]);
  makeChart('importanceChart', 'bar', sorted.map(e => e[0]),
    [{ label: 'Importance %', data: sorted.map(e => e[1]), backgroundColor: '#facc15' }]
  );
}

// ---- TOP TRACKS ----
async function loadTopTracks() {
  const tracks = await fetch(`${API}/top-tracks`).then(r => r.json());
  const tbody = document.querySelector('#tracks-table tbody');
  tbody.innerHTML = tracks.map((t, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${t.track_name}</td>
      <td>${t.artists}</td>
      <td>${t.track_genre}</td>
      <td><b>${t.popularity}</b></td>
      <td>${t.danceability.toFixed(2)}</td>
      <td>${t.energy.toFixed(2)}</td>
      <td>${t.valence.toFixed(2)}</td>
    </tr>
  `).join('');
}

// ---- INIT ----
loadOverview();
loadGenres();
loadMood();
loadPatterns();
buildSliders();
loadImportance();
loadTopTracks();