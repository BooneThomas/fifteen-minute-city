import { describe, it } from 'node:test';
import assert from 'node:assert/strict';

// Load the module
const scale = await import('../../site/js/scale.js');

describe('scoreColour', () => {
  it('returns a colour for each score 0-7', () => {
    for (let i = 0; i <= 7; i++) {
      const colour = scale.scoreColour(i);
      assert.ok(colour.startsWith('#'), `Score ${i} should return a hex colour`);
    }
  });

  it('clamps out-of-range scores', () => {
    assert.equal(scale.scoreColour(-1), scale.scoreColour(0));
    assert.equal(scale.scoreColour(10), scale.scoreColour(7));
  });
});

describe('minutesColour', () => {
  it('returns grey for null/undefined', () => {
    assert.equal(scale.minutesColour(null), '#cccccc');
    assert.equal(scale.minutesColour(undefined), '#cccccc');
  });

  it('returns a colour for valid minutes', () => {
    const colour = scale.minutesColour(10);
    assert.ok(colour.startsWith('#'));
  });

  it('returns red for high minutes', () => {
    const colour = scale.minutesColour(30);
    assert.equal(colour, '#d73027');
  });
});

describe('formatMinutes', () => {
  it('formats valid minutes', () => {
    assert.equal(scale.formatMinutes(5.0), '5.0 min');
  });

  it('shows unreachable for null', () => {
    assert.ok(scale.formatMinutes(null).includes('not reachable'));
  });
});

describe('scoreLegend', () => {
  it('returns 8 items (0-7)', () => {
    const items = scale.scoreLegend();
    assert.equal(items.length, 8);
    assert.ok(items[0].label.includes('0'));
    assert.ok(items[7].label.includes('7'));
  });
});

describe('minutesLegend', () => {
  it('returns items including N/A', () => {
    const items = scale.minutesLegend();
    assert.ok(items.length >= 6);
    assert.ok(items[items.length - 1].label.includes('N/A'));
  });
});

describe('gapColour', () => {
  it('returns green for 0 gaps', () => {
    assert.equal(scale.gapColour(0), '#1a9850');
  });

  it('returns red for 7 gaps', () => {
    assert.equal(scale.gapColour(7), '#a50026');
  });

  it('clamps out-of-range values', () => {
    assert.equal(scale.gapColour(-1), scale.gapColour(0));
    assert.equal(scale.gapColour(10), scale.gapColour(7));
  });
});

describe('gapLegend', () => {
  it('returns 8 items (0-7)', () => {
    const items = scale.gapLegend();
    assert.equal(items.length, 8);
    assert.ok(items[0].label.includes('0'));
    assert.ok(items[7].label.includes('7'));
  });
});
