/**
 * Pure functions for colour scales, legend steps, and formatting.
 * No side effects, no DOM access — unit-testable.
 */

/** Colour-blind-safe sequential palette for scores 0–7. */
const SCORE_COLOURS = [
  '#d73027', // 0 — red (no categories)
  '#f46d43', // 1
  '#fdae61', // 2
  '#fee08b', // 3
  '#d9ef8b', // 4
  '#a6d96a', // 5
  '#66bd63', // 6
  '#1a9850', // 7 — green (all categories)
];

/** Sequential palette for gap count (0 = green, 7 = red). */
const GAP_COLOURS = [
  '#1a9850', // 0 gaps
  '#66bd63', // 1
  '#a6d96a', // 2
  '#fee08b', // 3
  '#fdae61', // 4
  '#f46d43', // 5
  '#d73027', // 6
  '#a50026', // 7
];

function gapColour(gapCount) {
  const idx = Math.max(0, Math.min(gapCount, GAP_COLOURS.length - 1));
  return GAP_COLOURS[idx];
}

function gapLegend() {
  return GAP_COLOURS.map(function (colour, i) {
    return { label: i + ' missing', colour: colour };
  });
}

/** Sequential palette for per-category minutes (low = green, high = red). */
const MINUTES_BREAKS = [0, 5, 10, 15, 20, 25];
const MINUTES_COLOURS = ['#1a9850', '#66bd63', '#a6d96a', '#fee08b', '#f46d43', '#d73027'];

/**
 * Get the fill colour for a hexagon's score.
 * @param {number} score - 0 to 7
 * @returns {string} CSS colour
 */
function scoreColour(score) {
  const idx = Math.max(0, Math.min(score, SCORE_COLOURS.length - 1));
  return SCORE_COLOURS[idx];
}

/**
 * Get the fill colour for minutes to a category.
 * @param {number|null} minutes - walking minutes, or null if unreachable
 * @returns {string} CSS colour
 */
function minutesColour(minutes) {
  if (minutes === null || minutes === undefined) return '#cccccc';
  for (let i = 0; i < MINUTES_BREAKS.length; i++) {
    if (minutes <= MINUTES_BREAKS[i]) return MINUTES_COLOURS[Math.max(0, i - 1)];
  }
  return MINUTES_COLOURS[MINUTES_COLOURS.length - 1];
}

/**
 * Format minutes for display.
 * @param {number|null} minutes
 * @returns {string}
 */
function formatMinutes(minutes) {
  if (minutes === null || minutes === undefined) return 'not reachable within 25 min';
  return minutes.toFixed(1) + ' min';
}

/**
 * Build legend items for the score layer.
 * @returns {Array<{label: string, colour: string}>}
 */
function scoreLegend() {
  return SCORE_COLOURS.map(function (colour, i) {
    return { label: i + ' / 7', colour: colour };
  });
}

/**
 * Build legend items for the minutes layer.
 * @returns {Array<{label: string, colour: string}>}
 */
function minutesLegend() {
  var items = [];
  for (var i = 0; i < MINUTES_BREAKS.length; i++) {
    var label = i === 0 ? '0 min' : '≤ ' + MINUTES_BREAKS[i] + ' min';
    items.push({ label: label, colour: MINUTES_COLOURS[i] });
  }
  items.push({ label: '> 25 min / N/A', colour: '#cccccc' });
  return items;
}

// Export for testing (Node.js) or use as globals in the browser
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    scoreColour, minutesColour, gapColour, formatMinutes,
    scoreLegend, minutesLegend, gapLegend,
    SCORE_COLOURS, MINUTES_BREAKS, MINUTES_COLOURS, GAP_COLOURS,
  };
}
