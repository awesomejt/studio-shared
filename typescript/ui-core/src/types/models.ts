/** Shared model types — domain-neutral (no course/video/playlist words). */

import type { AssetProgress } from './enums';

export interface TodoItem {
  id: number;
  /** Foreign key to the parent entity in the consuming app's domain. */
  entity_id: number;
  title: string;
  is_completed: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface AuditEvent {
  id: number;
  organization: string;
  entity_type: string;
  entity_id: string;
  action: string;
  actor: string;
  changes?: Record<string, unknown>;
  created_at: string;
}

export interface Setting {
  key: string;
  value: unknown;
  description?: string;
  updated_at?: string;
}

export interface Organization {
  id: number;
  key: string;
  display_name: string;
  settings?: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
}

/** Generic entity carrying asset_progress — used by AssetProgress component. */
export interface WithAssetProgress {
  asset_progress?: AssetProgress;
}
