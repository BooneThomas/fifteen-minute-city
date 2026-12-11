/**
 * Map application: data loading, controls, hex layer, tooltips.
 * Depends on Leaflet (L) and scale.js (scoreColour, minutesColour, etc.)
 */
(function () {
  'use strict';

  // City centres (approximate)
  var CITIES = {
    gent: { lat: 51.054, lng: 3.7174, zoom: 13, name: 'Ghent' },
    eindhoven: { lat: 51.4416, lng: 5.4697, zoom: 13, name: 'Eindhoven' },
    leuven: { lat: 50.8798, lng: 4.7005, zoom: 13, name: 'Leuven' },
  };

  // Base path for data files (works under /fifteen-minute-city/ on GitHub Pages)
  var basePath = (function () {
    var path = window.location.pathname;
    // If served from a subdirectory, include it
    var idx = path.lastIndexOf('/');
    return idx > 0 ? path.substring(0, idx + 1) : '/';
  })();

  // State
  var state = {
    city: 'gent',
    layer: 'score',
    threshold: 15,
    opacity: 0.7,
    filterMin: 0,
    filterMax: 7,
    data: {},       // { gent: geojson, eindhoven: geojson }
    summary: null,  // summary.json content
  };

  // Map
  var map = L.map('map', { zoomControl: true }).setView(
    [CITIES.gent.lat, CITIES.gent.lng], CITIES.gent.zoom
  );

  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    maxZoom: 18,
  }).addTo(map);

  var hexLayer = null;

  // --- Data loading ---

  function loadData(city, callback) {
    if (state.data[city]) { callback(); return; }
    var url = basePath + 'data/' + city + '_hex.geojson';
    fetch(url)
      .then(function (r) { return r.json(); })
      .then(function (json) {
        state.data[city] = json;
        // Show fixture banner if data is from fixture
        if (json.fixture) {
          var banner = document.getElementById('fixture-banner');
          if (banner) banner.style.display = 'block';
        }
        callback();
      })
      .catch(function (err) {
        console.error('Failed to load ' + city + ' data:', err);
      });
  }

  function loadSummary() {
    fetch(basePath + 'data/summary.json')
      .then(function (r) { return r.json(); })
      .then(function (json) {
        state.summary = json;
        updateSummaryTable();
        updateCategoryTable();
        updateSnapshotTable();
        drawAccessProfile();
        updateNearMissBreakdown();
      })
      .catch(function (err) { console.error('Failed to load summary:', err); });
  }

  // --- Rendering ---

  function styleFeature(feature) {
    var props = feature.properties;
    var colour;
    var score = recomputeScore(props, state.threshold);

    if (state.layer === 'score') {
      colour = scoreColour(score);
    } else if (state.layer === 'desert') {
      colour = score <= 2 ? '#dc3545' : '#28a745';
    } else if (state.layer === 'gap') {
      colour = gapColour(7 - score);
    } else {
      var minCol = 'min_' + state.layer;
      colour = minutesColour(props[minCol]);
    }

    var visible = score >= state.filterMin && score <= state.filterMax;

    return {
      fillColor: colour,
      fillOpacity: visible ? state.opacity : 0,
      weight: visible ? 0.5 : 0,
      color: '#666',
      opacity: visible ? 0.3 : 0,
    };
  }

  function recomputeScore(props, threshold) {
    var categories = [
      'groceries', 'healthcare', 'education', 'green_space',
      'public_transport', 'culture', 'sport',
    ];
    var score = 0;
    for (var i = 0; i < categories.length; i++) {
      var val = props['min_' + categories[i]];
      if (val !== null && val !== undefined && val <= threshold) {
        score++;
      }
    }
    return score;
  }

  function onEachFeature(feature, layer) {
    layer.on('click', function () { showPopup(feature, layer); });
    layer.on('mouseover', function () { showPopup(feature, layer); });
  }

  function showPopup(feature, layer) {
    var p = feature.properties;
    var score = recomputeScore(p, state.threshold);
    var html = '<b>Score: ' + score + ' / 7</b>';
    if (p.h3) html += ' <span style="color:#6c757d;font-size:0.75em">(' + p.h3.substring(0, 8) + '…)</span>';
    html += '<br>';
    var categories = [
      ['groceries', 'Groceries'], ['healthcare', 'Healthcare'],
      ['education', 'Education'], ['green_space', 'Green space'],
      ['public_transport', 'Public transport'], ['culture', 'Culture'],
      ['sport', 'Sport'],
    ];
    for (var i = 0; i < categories.length; i++) {
      var key = categories[i][0];
      var name = categories[i][1];
      var val = p['min_' + key];
      var reachable = val !== null && val !== undefined && val <= state.threshold;
      var icon = reachable ? '✓' : '✗';
      var colour = reachable ? '#198754' : '#dc3545';
      var extra = '';
      if (!reachable && val !== null && val !== undefined) {
        var overshoot = (val - state.threshold).toFixed(1);
        extra = ' <span style="color:#6c757d;font-size:0.85em">(+' + overshoot + ' min)</span>';
      }
      html += '<span style="color:' + colour + '">' + icon + '</span> ' + name + ': ' + formatMinutes(val) + extra + '<br>';
    }
    layer.bindPopup(html, { maxWidth: 250 }).openPopup();
  }

  function updateHexLayer() {
    var geojson = state.data[state.city];
    if (!geojson) return;

    if (hexLayer) { map.removeLayer(hexLayer); }

    hexLayer = L.geoJSON(geojson, {
      style: styleFeature,
      onEachFeature: onEachFeature,
    }).addTo(map);

    var total = geojson.features.length;
    var visible = 0;
    for (var i = 0; i < geojson.features.length; i++) {
      var s = recomputeScore(geojson.features[i].properties, state.threshold);
      if (s >= state.filterMin && s <= state.filterMax) visible++;
    }
    var statsEl = document.getElementById('filter-stats');
    if (statsEl) {
      if (state.filterMin === 0 && state.filterMax === 7) {
        statsEl.textContent = total + ' hexagons';
      } else {
        statsEl.textContent = visible + ' of ' + total + ' hexagons shown';
      }
    }
    updateScoreDistribution(geojson);
  }

  function updateScoreDistribution(geojson) {
    var container = document.getElementById('score-distribution');
    var labels = document.getElementById('score-dist-labels');
    if (!container || !labels) return;

    var counts = [0, 0, 0, 0, 0, 0, 0, 0];
    for (var i = 0; i < geojson.features.length; i++) {
      var s = recomputeScore(geojson.features[i].properties, state.threshold);
      counts[s]++;
    }

    var maxCount = Math.max.apply(null, counts);
    if (maxCount === 0) maxCount = 1;

    container.innerHTML = '';
    labels.innerHTML = '';
    for (var j = 0; j <= 7; j++) {
      var pct = (counts[j] / maxCount) * 100;
      var bar = document.createElement('div');
      bar.style.flex = '1';
      bar.style.height = Math.max(pct, 2) + '%';
      bar.style.background = scoreColour(j);
      bar.style.borderRadius = '2px 2px 0 0';
      bar.title = j + ': ' + counts[j] + ' hex';
      container.appendChild(bar);

      var lbl = document.createElement('div');
      lbl.style.flex = '1';
      lbl.style.textAlign = 'center';
      lbl.textContent = String(j);
      labels.appendChild(lbl);
    }
  }

  function updateLegend() {
    var legendEl = document.getElementById('legend');
    var items;

    if (state.layer === 'score') {
      items = scoreLegend();
    } else if (state.layer === 'desert') {
      items = [
        { colour: '#dc3545', label: 'Desert (score ≤ 2)' },
        { colour: '#28a745', label: 'Served (score > 2)' },
      ];
    } else if (state.layer === 'gap') {
      items = gapLegend();
    } else {
      items = minutesLegend();
    }

    legendEl.innerHTML = items.map(function (item) {
      return '<div class="legend-item">' +
        '<div class="legend-swatch" style="background:' + item.colour + '"></div>' +
        '<span>' + item.label + '</span></div>';
    }).join('');
  }

  function updateSummaryTable() {
    var body = document.getElementById('summary-body');
    if (!state.summary || !state.summary.cities) { body.innerHTML = ''; return; }

    var gent = state.summary.cities.gent || {};
    var eindhoven = state.summary.cities.eindhoven || {};
    var leuven = state.summary.cities.leuven || {};

    var rows = [
      ['Hexagons', gent.n_hex || '—', eindhoven.n_hex || '—', leuven.n_hex || '—'],
      ['Mean score', gent.mean_score || '—', eindhoven.mean_score || '—', leuven.mean_score || '—'],
      ['Full score (%)', pct(gent.share_max_score), pct(eindhoven.share_max_score), pct(leuven.share_max_score)],
      ['Pop-weighted', popScore(gent), popScore(eindhoven), popScore(leuven)],
      ['Gini (equity)', giniStr(gent), giniStr(eindhoven), giniStr(leuven)],
      ['Desert (score ≤ 2)', pct(gent.share_desert), pct(eindhoven.share_desert), pct(leuven.share_desert)],
      ['P10 / P90', p10p90(gent), p10p90(eindhoven), p10p90(leuven)],
      ['Walkability index', wiStr(gent), wiStr(eindhoven), wiStr(leuven)],
      ['Inner / Outer', innerOuter(gent), innerOuter(eindhoven), innerOuter(leuven)],
      ["Moran's I", moranStr(gent), moranStr(eindhoven), moranStr(leuven)],
      ['Near miss', nearMissStr(gent), nearMissStr(eindhoven), nearMissStr(leuven)],
      ['Desert clusters', clusterStr(gent), clusterStr(eindhoven), clusterStr(leuven)],
      ['Score stability', stabilityStr(gent), stabilityStr(eindhoven), stabilityStr(leuven)],
      ['Bottleneck', bottleneck(gent), bottleneck(eindhoven), bottleneck(leuven)],
    ];

    body.innerHTML = rows.map(function (r) {
      return '<tr><td>' + r[0] + '</td><td>' + r[1] + '</td><td>' + r[2] + '</td><td>' + r[3] + '</td></tr>';
    }).join('');
  }

  function pct(val) {
    if (val === undefined || val === null) return '—';
    return (val * 100).toFixed(1) + '%';
  }

  function giniStr(city) {
    var val = city.gini_score;
    if (val === undefined || val === null) return '—';
    return val.toFixed(3);
  }

  function popScore(city) {
    var val = city.pop_weighted_mean_score;
    if (val === undefined || val === null) return '—';
    return val.toFixed(2);
  }

  function wiStr(city) {
    var val = city.walkability_index;
    if (val === undefined || val === null) return '—';
    return val.toFixed(1) + ' / 100';
  }

  function innerOuter(city) {
    var inner = city.inner_mean_score;
    var outer = city.outer_mean_score;
    if (inner === undefined || outer === undefined) return '—';
    return inner.toFixed(1) + ' / ' + outer.toFixed(1);
  }

  function moranStr(city) {
    var val = city.morans_i;
    if (val === undefined || val === null) return '—';
    return val.toFixed(3);
  }

  function nearMissStr(city) {
    var count = city.near_miss_count;
    var share = city.near_miss_share;
    if (count === undefined || count === null) return '—';
    return count + ' (' + (share * 100).toFixed(1) + '%)';
  }

  function clusterStr(city) {
    var n = city.desert_cluster_count;
    var big = city.desert_largest_cluster;
    if (n === undefined || n === null) return '—';
    return n + ' (max ' + big + ')';
  }

  function stabilityStr(city) {
    var val = city.score_stability;
    if (val === undefined || val === null) return '—';
    return (val * 100).toFixed(1) + '%';
  }

  function p10p90(city) {
    var p10 = city.p10_score;
    var p90 = city.p90_score;
    if (p10 === undefined || p90 === undefined) return '—';
    return p10.toFixed(1) + ' / ' + p90.toFixed(1);
  }

  function updateCategoryTable() {
    var body = document.getElementById('category-body');
    if (!state.summary || !state.summary.cities) { body.innerHTML = ''; return; }

    var cats = [
      ['groceries', 'Groceries'], ['healthcare', 'Healthcare'],
      ['education', 'Education'], ['green_space', 'Green space'],
      ['public_transport', 'Transit'], ['culture', 'Culture'],
      ['sport', 'Sport'],
    ];
    var cities = ['gent', 'eindhoven', 'leuven'];

    body.innerHTML = cats.map(function (cat) {
      var cells = cities.map(function (ck) {
        var city = state.summary.cities[ck] || {};
        if (!city.categories || !city.categories[cat[0]]) return '<td>—</td>';
        var share = city.categories[cat[0]].share_reachable;
        return '<td>' + (share * 100).toFixed(0) + '%</td>';
      }).join('');
      return '<tr><td>' + cat[1] + '</td>' + cells + '</tr>';
    }).join('');
  }

  function bottleneck(city) {
    if (!city.categories) return '—';
    var worst = null;
    var worstShare = 1;
    var labels = {
      groceries: 'Groceries', healthcare: 'Healthcare',
      education: 'Education', green_space: 'Green sp.',
      public_transport: 'Transit', culture: 'Culture', sport: 'Sport',
    };
    for (var cat in city.categories) {
      var share = city.categories[cat].share_reachable;
      if (share < worstShare) { worstShare = share; worst = cat; }
    }
    if (!worst) return '—';
    return labels[worst] + ' ' + (worstShare * 100).toFixed(0) + '%';
  }

  function updateSnapshotTable() {
    var body = document.getElementById('snapshot-body');
    if (!body || !state.summary || !state.summary.snapshot) { return; }

    var snapshots = state.summary.snapshot.snapshots || [];
    var names = { gent: 'Ghent', eindhoven: 'Eindhoven', leuven: 'Leuven' };
    body.innerHTML = snapshots.map(function (s) {
      var dests = s.dest_counts || {};
      var totalDests = 0;
      for (var k in dests) totalDests += dests[k];
      var time = (s.download_time_utc || '').substring(0, 16).replace('T', ' ');
      return '<tr><td>' + (names[s.city] || s.city) + '</td>' +
        '<td>' + (s.node_count || '—') + '</td>' +
        '<td>' + totalDests + '</td>' +
        '<td>' + time + '</td></tr>';
    }).join('');
  }

  // --- Controls ---

  document.getElementById('city-buttons').addEventListener('click', function (e) {
    var btn = e.target.closest('button');
    if (!btn || !btn.dataset.city) return;
    state.city = btn.dataset.city;
    // Update button styles
    var buttons = document.querySelectorAll('#city-buttons button');
    for (var i = 0; i < buttons.length; i++) buttons[i].classList.remove('active');
    btn.classList.add('active');
    // Pan map
    var c = CITIES[state.city];
    map.setView([c.lat, c.lng], c.zoom);
    document.title = '15-Minute City: ' + c.name;
    // Load and render
    loadData(state.city, function () { updateHexLayer(); });
    drawAccessProfile();
    updateNearMissBreakdown();
    updateCityInsight();
  });

  document.getElementById('layer-select').addEventListener('change', function (e) {
    state.layer = e.target.value;
    updateHexLayer();
    updateLegend();
  });

  document.getElementById('threshold-select').addEventListener('change', function (e) {
    state.threshold = parseInt(e.target.value, 10);
    document.getElementById('threshold-label').textContent = state.threshold;
    updateHexLayer();
  });

  document.getElementById('opacity-slider').addEventListener('input', function (e) {
    state.opacity = parseInt(e.target.value, 10) / 100;
    document.getElementById('opacity-label').textContent = e.target.value;
    updateHexLayer();
  });

  function updateFilterLabel() {
    document.getElementById('filter-label').textContent = state.filterMin + '–' + state.filterMax;
  }

  document.getElementById('filter-min').addEventListener('input', function (e) {
    state.filterMin = parseInt(e.target.value, 10);
    if (state.filterMin > state.filterMax) {
      state.filterMax = state.filterMin;
      document.getElementById('filter-max').value = state.filterMax;
    }
    updateFilterLabel();
    updateHexLayer();
  });

  document.getElementById('filter-max').addEventListener('input', function (e) {
    state.filterMax = parseInt(e.target.value, 10);
    if (state.filterMax < state.filterMin) {
      state.filterMin = state.filterMax;
      document.getElementById('filter-min').value = state.filterMin;
    }
    updateFilterLabel();
    updateHexLayer();
  });

  // --- Keyboard shortcuts ---

  document.addEventListener('keydown', function (e) {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT') return;
    var cityKeys = { '1': 'gent', '2': 'eindhoven', '3': 'leuven' };
    var city = cityKeys[e.key];
    if (city) {
      var btn = document.querySelector('#city-buttons button[data-city="' + city + '"]');
      if (btn) btn.click();
    }
  });

  // --- CSV export ---

  document.getElementById('export-csv').addEventListener('click', function () {
    var geojson = state.data[state.city];
    if (!geojson) return;

    var cats = ['groceries', 'healthcare', 'education', 'green_space', 'public_transport', 'culture', 'sport'];
    var header = ['h3', 'score'].concat(cats.map(function (c) { return 'min_' + c; }));
    var rows = [header.join(',')];

    for (var i = 0; i < geojson.features.length; i++) {
      var p = geojson.features[i].properties;
      var s = recomputeScore(p, state.threshold);
      if (s < state.filterMin || s > state.filterMax) continue;
      var row = [p.h3, s];
      for (var j = 0; j < cats.length; j++) {
        var v = p['min_' + cats[j]];
        row.push(v === null || v === undefined ? '' : v);
      }
      rows.push(row.join(','));
    }

    var blob = new Blob([rows.join('\n')], { type: 'text/csv' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = state.city + '_export.csv';
    a.click();
    URL.revokeObjectURL(url);
  });

  // --- URL hash state ---

  function readHash() {
    var params = {};
    var hash = window.location.hash.substring(1);
    hash.split('&').forEach(function (part) {
      var kv = part.split('=');
      if (kv.length === 2) params[kv[0]] = decodeURIComponent(kv[1]);
    });
    return params;
  }

  function writeHash() {
    var parts = ['city=' + state.city, 'layer=' + state.layer];
    if (state.threshold !== 15) parts.push('threshold=' + state.threshold);
    window.location.hash = parts.join('&');
  }

  function applyHash() {
    var params = readHash();
    if (params.city && CITIES[params.city]) {
      state.city = params.city;
      var btns = document.querySelectorAll('#city-buttons button');
      for (var i = 0; i < btns.length; i++) {
        btns[i].classList.toggle('active', btns[i].getAttribute('data-city') === state.city);
      }
    }
    if (params.layer) {
      state.layer = params.layer;
      document.getElementById('layer-select').value = params.layer;
    }
    if (params.threshold) {
      state.threshold = parseInt(params.threshold, 10);
      document.getElementById('threshold-select').value = state.threshold;
      document.getElementById('threshold-label').textContent = state.threshold;
    }
  }

  // --- Access profile chart ---

  function drawAccessProfile() {
    var canvas = document.getElementById('profile-canvas');
    if (!canvas || !state.summary || !state.summary.cities) return;
    var ctx = canvas.getContext('2d');
    var w = canvas.width;
    var h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    var colours = { gent: '#0d6efd', eindhoven: '#fd7e14', leuven: '#198754' };
    var pad = { left: 35, right: 10, top: 10, bottom: 25 };
    var pw = w - pad.left - pad.right;
    var ph = h - pad.top - pad.bottom;

    // Axes
    ctx.strokeStyle = '#ccc';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(pad.left, pad.top);
    ctx.lineTo(pad.left, h - pad.bottom);
    ctx.lineTo(w - pad.right, h - pad.bottom);
    ctx.stroke();

    // Y-axis labels
    ctx.fillStyle = '#666';
    ctx.font = '9px sans-serif';
    ctx.textAlign = 'right';
    for (var yp = 0; yp <= 100; yp += 25) {
      var y = pad.top + ph - (yp / 100 * ph);
      ctx.fillText(yp + '%', pad.left - 3, y + 3);
    }

    // X-axis labels
    ctx.textAlign = 'center';
    var thresholds = [5, 10, 15, 20, 25, 30];
    for (var ti = 0; ti < thresholds.length; ti++) {
      var x = pad.left + (ti / (thresholds.length - 1)) * pw;
      ctx.fillText(thresholds[ti] + 'm', x, h - pad.bottom + 14);
    }

    // Draw lines
    var cities = ['gent', 'eindhoven', 'leuven'];
    for (var ci = 0; ci < cities.length; ci++) {
      var city = state.summary.cities[cities[ci]];
      if (!city || !city.access_profile) continue;
      var profile = city.access_profile;

      ctx.strokeStyle = colours[cities[ci]];
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (var pi = 0; pi < profile.length; pi++) {
        var px = pad.left + (pi / (profile.length - 1)) * pw;
        var py = pad.top + ph - (profile[pi].share_full * ph);
        if (pi === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
    }

    // 15-min reference line
    var idx15 = thresholds.indexOf(15);
    if (idx15 >= 0) {
      var rx = pad.left + (idx15 / (thresholds.length - 1)) * pw;
      ctx.strokeStyle = '#dc354566';
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(rx, pad.top);
      ctx.lineTo(rx, h - pad.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }

  // --- City insight ---

  var INSIGHTS = {
    gent: 'Ghent has the most room for improvement: 50 desert clusters and 687 hexagons missing culture facilities. Adding cultural venues in peripheral areas would have the highest impact of any single intervention across all three cities.',
    eindhoven: "Eindhoven's population-weighted score (6.74) far exceeds its area-weighted score (5.28), showing that most residents live in well-served areas. The largest desert cluster (78 hex) is in the southern suburbs — one new healthcare facility there could serve the most underserved residents.",
    leuven: 'Leuven is closest to the 15-minute city ideal (walkability index 82.9). With only 10 small desert clusters and 27.3% near-miss hexagons, modest improvements to pedestrian routes or a few new grocery stores could bring the city very close to full coverage.'
  };

  function updateCityInsight() {
    var el = document.getElementById('city-insight');
    if (!el) return;
    var text = INSIGHTS[state.city];
    if (text) { el.textContent = text; el.style.display = 'block'; }
    else { el.style.display = 'none'; }
  }

  // --- Near-miss breakdown ---

  function updateNearMissBreakdown() {
    var el = document.getElementById('nearmiss-bars');
    if (!el || !state.summary || !state.summary.cities) { if (el) el.innerHTML = ''; return; }
    var city = state.summary.cities[state.city];
    if (!city || !city.near_miss_categories) { el.innerHTML = ''; return; }
    var cats = city.near_miss_categories;
    var entries = Object.keys(cats).map(function (k) { return { cat: k, count: cats[k] }; });
    entries.sort(function (a, b) { return b.count - a.count; });
    var maxCount = entries.length > 0 ? entries[0].count : 1;
    el.innerHTML = entries.map(function (e) {
      var pct = Math.round(e.count / maxCount * 100);
      return '<div style="margin:2px 0;display:flex;align-items:center;gap:4px">' +
        '<span style="width:100px;text-align:right;flex-shrink:0">' + e.cat.replace('_', ' ') + '</span>' +
        '<div style="flex:1;background:#e9ecef;border-radius:2px;height:14px">' +
        '<div style="width:' + pct + '%;background:#fd7e14;border-radius:2px;height:100%"></div>' +
        '</div><span>' + e.count + '</span></div>';
    }).join('');
  }

  // --- Init ---

  applyHash();
  loadSummary();
  updateLegend();
  updateCityInsight();
  loadData(state.city, function () {
    updateHexLayer();
    var c = CITIES[state.city];
    map.setView([c.lat, c.lng], c.zoom);
  });
  // Preload other cities for instant switching
  var preloadCities = ['gent', 'eindhoven', 'leuven'].filter(function (c) { return c !== state.city; });
  preloadCities.forEach(function (c) { loadData(c, function () {}); });

  // --- Mobile sidebar toggle ---
  var toggleBtn = document.getElementById('sidebar-toggle');
  if (toggleBtn) {
    toggleBtn.addEventListener('click', function () {
      var sidebar = document.getElementById('sidebar');
      sidebar.classList.toggle('collapsed');
      map.invalidateSize();
    });
  }

  // Update hash on state change
  var origSwitchCity = document.getElementById('city-buttons');
  origSwitchCity.addEventListener('click', function () { setTimeout(writeHash, 50); });
  document.getElementById('layer-select').addEventListener('change', function () { setTimeout(writeHash, 50); });
  document.getElementById('threshold-select').addEventListener('change', function () { setTimeout(writeHash, 50); });

})();
