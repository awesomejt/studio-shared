import { describe, expect, it } from 'vitest';
import {
  ASSET_STATES,
  ASSET_TYPES,
  normalizeAssetProgress,
} from '../src/types/enums';

describe('ASSET_TYPES', () => {
  it('has 9 entries', () => {
    expect(ASSET_TYPES).toHaveLength(9);
  });

  it('starts with outline and ends with captions', () => {
    expect(ASSET_TYPES[0]).toBe('outline');
    expect(ASSET_TYPES[ASSET_TYPES.length - 1]).toBe('captions');
  });
});

describe('ASSET_STATES', () => {
  it('has 5 entries', () => {
    expect(ASSET_STATES).toHaveLength(5);
  });

  it('includes not_applicable and done', () => {
    expect(ASSET_STATES).toContain('not_applicable');
    expect(ASSET_STATES).toContain('done');
  });
});

describe('normalizeAssetProgress', () => {
  it('fills missing keys with not_started', () => {
    const result = normalizeAssetProgress({});
    for (const key of ASSET_TYPES) {
      expect(result[key]).toBe('not_started');
    }
  });

  it('preserves valid values', () => {
    const result = normalizeAssetProgress({ outline: 'done', script: 'in_progress' });
    expect(result.outline).toBe('done');
    expect(result.script).toBe('in_progress');
  });

  it('replaces invalid values with not_started', () => {
    const result = normalizeAssetProgress({ outline: 'banana' as never });
    expect(result.outline).toBe('not_started');
  });

  it('handles undefined input', () => {
    const result = normalizeAssetProgress(undefined);
    for (const key of ASSET_TYPES) {
      expect(result[key]).toBe('not_started');
    }
  });
});
