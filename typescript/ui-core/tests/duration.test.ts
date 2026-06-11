import { describe, expect, it } from 'vitest';
import {
  combineMinutesSeconds,
  combineOptionalMinutesSeconds,
  formatDuration,
  sanitizeSeconds,
  splitOptionalSeconds,
  splitSeconds,
} from '../src/lib/duration';

describe('sanitizeSeconds', () => {
  it('returns 0 for NaN', () => expect(sanitizeSeconds('abc')).toBe(0));
  it('returns 0 for negative', () => expect(sanitizeSeconds(-5)).toBe(0));
  it('floors floats', () => expect(sanitizeSeconds(3.9)).toBe(3));
  it('accepts string numbers', () => expect(sanitizeSeconds('90')).toBe(90));
});

describe('splitSeconds', () => {
  it('splits 90 to 1m 30s', () => {
    expect(splitSeconds(90)).toEqual({ minutes: 1, seconds: 30 });
  });
  it('splits 0 to 0m 0s', () => {
    expect(splitSeconds(0)).toEqual({ minutes: 0, seconds: 0 });
  });
  it('splits 3661 to 61m 1s', () => {
    expect(splitSeconds(3661)).toEqual({ minutes: 61, seconds: 1 });
  });
});

describe('combineMinutesSeconds', () => {
  it('combines 1m 30s to 90', () => expect(combineMinutesSeconds(1, 30)).toBe(90));
  it('clamps seconds at 59', () => expect(combineMinutesSeconds(0, 60)).toBe(59));
  it('handles negative inputs as 0', () => expect(combineMinutesSeconds(-1, -5)).toBe(0));
});

describe('splitOptionalSeconds', () => {
  it('returns empty strings for undefined', () => {
    expect(splitOptionalSeconds(undefined)).toEqual({ minutes: '', seconds: '' });
  });
  it('returns empty strings for empty string', () => {
    expect(splitOptionalSeconds('')).toEqual({ minutes: '', seconds: '' });
  });
  it('splits 90 to string pair', () => {
    expect(splitOptionalSeconds(90)).toEqual({ minutes: '1', seconds: '30' });
  });
});

describe('combineOptionalMinutesSeconds', () => {
  it('returns undefined when both empty', () => {
    expect(combineOptionalMinutesSeconds('', '')).toBeUndefined();
  });
  it('combines when one field present', () => {
    expect(combineOptionalMinutesSeconds('2', '')).toBe(120);
  });
  it('combines 1m 30s to 90', () => {
    expect(combineOptionalMinutesSeconds('1', '30')).toBe(90);
  });
});

describe('formatDuration', () => {
  it('formats 0 as 00:00', () => expect(formatDuration(0)).toBe('00:00'));
  it('formats 90 as 01:30', () => expect(formatDuration(90)).toBe('01:30'));
  it('includes hours when >= 3600', () => expect(formatDuration(3661)).toBe('1:01:01'));
  it('pads sub-10 minutes', () => expect(formatDuration(600)).toBe('10:00'));
});
