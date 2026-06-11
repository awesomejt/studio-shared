import type { AssetState, AssetType } from '../types/enums';
import {
  ASSET_STATE_LABELS,
  ASSET_STATES,
  ASSET_TYPE_LABELS,
  ASSET_TYPES,
  normalizeAssetProgress,
} from '../types/enums';

const STATE_COLORS: Record<AssetState, string> = {
  not_applicable: 'bg-gray-100 text-gray-500',
  not_started: 'bg-gray-100 text-gray-600',
  in_progress: 'bg-blue-100 text-blue-700',
  blocked: 'bg-red-100 text-red-700',
  done: 'bg-green-100 text-green-700',
};

interface AssetProgressProps {
  progress?: Record<string, unknown>;
  /** If provided, renders a select per field instead of a badge. */
  onChange?: (type: AssetType, state: AssetState) => void;
  className?: string;
}

export function AssetProgress({ progress, onChange, className = '' }: AssetProgressProps) {
  const normalized = normalizeAssetProgress(progress);

  return (
    <div className={`grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3 ${className}`}>
      {ASSET_TYPES.map((type) => {
        const state = normalized[type];
        const label = ASSET_TYPE_LABELS[type];
        const stateLabel = ASSET_STATE_LABELS[state];
        const colorClass = STATE_COLORS[state];

        return (
          <div
            key={type}
            className="flex items-center justify-between rounded-md border border-gray-200 px-3 py-2"
          >
            <span className="text-sm text-gray-700">{label}</span>
            {onChange ? (
              <select
                value={state}
                onChange={(e) => onChange(type, e.target.value as AssetState)}
                className="ml-2 rounded border border-gray-300 px-1 py-0.5 text-xs"
              >
                {ASSET_STATES.map((s) => (
                  <option key={s} value={s}>
                    {ASSET_STATE_LABELS[s]}
                  </option>
                ))}
              </select>
            ) : (
              <span
                className={`ml-2 inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${colorClass}`}
              >
                {stateLabel}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
