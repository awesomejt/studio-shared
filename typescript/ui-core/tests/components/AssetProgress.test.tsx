// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { AssetProgress } from '../../src/components/AssetProgress';
import { ASSET_TYPE_LABELS, ASSET_STATE_LABELS } from '../../src/types/enums';

afterEach(() => cleanup());

describe('AssetProgress', () => {
  it('renders all asset types', () => {
    render(<AssetProgress />);
    // Should show labels for every known asset type
    for (const label of Object.values(ASSET_TYPE_LABELS)) {
      expect(screen.getByText(label)).toBeTruthy();
    }
  });

  it('renders not_started badge as default', () => {
    render(<AssetProgress progress={{}} />);
    const badges = screen.getAllByText(ASSET_STATE_LABELS.not_started);
    expect(badges.length).toBeGreaterThan(0);
  });

  it('shows provided state values', () => {
    const progress = { outline: 'done', script: 'in_progress' };
    render(<AssetProgress progress={progress} />);
    expect(screen.getByText(ASSET_STATE_LABELS.done)).toBeTruthy();
    expect(screen.getByText(ASSET_STATE_LABELS.in_progress)).toBeTruthy();
  });

  it('renders selects when onChange provided', () => {
    render(<AssetProgress onChange={vi.fn()} />);
    const selects = screen.getAllByRole('combobox');
    expect(selects.length).toBeGreaterThan(0);
  });

  it('calls onChange with type and new state', () => {
    const onChange = vi.fn();
    render(<AssetProgress progress={{}} onChange={onChange} />);
    const selects = screen.getAllByRole('combobox');
    fireEvent.change(selects[0], { target: { value: 'done' } });
    expect(onChange).toHaveBeenCalledWith(expect.any(String), 'done');
  });
});
