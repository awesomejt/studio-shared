/** Canonical vocabulary — mirrors studio_core/enums.py. Keep in lockstep. */

export const ASSET_TYPES = [
  'outline',
  'script',
  'audio_recording',
  'audio_editing',
  'video_recording',
  'video_editing',
  'illustrations',
  'titles',
  'captions',
] as const;

export type AssetType = (typeof ASSET_TYPES)[number];

export const ASSET_STATES = [
  'not_applicable',
  'not_started',
  'in_progress',
  'blocked',
  'done',
] as const;

export type AssetState = (typeof ASSET_STATES)[number];

/** Label map for display — add entries here when ASSET_TYPES grows. */
export const ASSET_TYPE_LABELS: Record<AssetType, string> = {
  outline: 'Outline',
  script: 'Script',
  audio_recording: 'Audio Recording',
  audio_editing: 'Audio Editing',
  video_recording: 'Video Recording',
  video_editing: 'Video Editing',
  illustrations: 'Illustrations / Diagrams',
  titles: 'Titles',
  captions: 'Captions',
};

export const ASSET_STATE_LABELS: Record<AssetState, string> = {
  not_applicable: 'N/A',
  not_started: 'Not Started',
  in_progress: 'In Progress',
  blocked: 'Blocked',
  done: 'Done',
};

export const DEFAULT_ORGANIZATION = 'default';

export type AssetProgress = Partial<Record<AssetType, AssetState>>;

export function normalizeAssetProgress(input?: Record<string, unknown>): Record<AssetType, AssetState> {
  const result = {} as Record<AssetType, AssetState>;
  for (const key of ASSET_TYPES) {
    const v = input?.[key];
    result[key] = (ASSET_STATES as readonly string[]).includes(v as string)
      ? (v as AssetState)
      : 'not_started';
  }
  return result;
}
