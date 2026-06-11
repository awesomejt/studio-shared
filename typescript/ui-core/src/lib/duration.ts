/**
 * Duration utilities — pure functions for working with second-based durations.
 * Extracted from course-management; domain references (ContentItem) removed.
 */

export function sanitizeSeconds(value: unknown): number {
  const parsed = Number(value);
  if (Number.isNaN(parsed) || parsed < 0) return 0;
  return Math.floor(parsed);
}

export function splitSeconds(totalSeconds: number): { minutes: number; seconds: number } {
  const safe = sanitizeSeconds(totalSeconds);
  return { minutes: Math.floor(safe / 60), seconds: safe % 60 };
}

export function combineMinutesSeconds(minutes: number, seconds: number): number {
  const m = Math.max(0, Math.floor(Number(minutes) || 0));
  const s = Math.max(0, Math.min(59, Math.floor(Number(seconds) || 0)));
  return m * 60 + s;
}

/** Returns empty strings when totalSeconds is absent (form-friendly). */
export function splitOptionalSeconds(totalSeconds: unknown): { minutes: string; seconds: string } {
  if (totalSeconds === undefined || totalSeconds === null || totalSeconds === '') {
    return { minutes: '', seconds: '' };
  }
  const safe = sanitizeSeconds(totalSeconds);
  return { minutes: String(Math.floor(safe / 60)), seconds: String(safe % 60) };
}

/** Returns undefined when both fields are empty. */
export function combineOptionalMinutesSeconds(
  minutes: string,
  seconds: string,
): number | undefined {
  if (!minutes.trim() && !seconds.trim()) return undefined;
  const m = Math.max(0, Math.floor(Number(minutes.trim()) || 0));
  const s = Math.max(0, Math.min(59, Math.floor(Number(seconds.trim()) || 0)));
  return m * 60 + s;
}

export function formatDuration(totalSeconds: number): string {
  const safe = sanitizeSeconds(totalSeconds);
  const h = Math.floor(safe / 3600);
  const m = Math.floor((safe % 3600) / 60);
  const s = safe % 60;
  if (h > 0) {
    return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}
