// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { DetailShell, DetailError, DetailLoading, StatusBadge } from '../../src/components/DetailLayout';

afterEach(() => cleanup());

describe('StatusBadge', () => {
  it('renders the status text', () => {
    render(<StatusBadge status="published" />);
    expect(screen.getByText('published')).toBeTruthy();
  });

  it('applies the provided colorClass', () => {
    const { container } = render(<StatusBadge status="draft" colorClass="bg-yellow-100 text-yellow-700" />);
    const el = container.firstElementChild as HTMLElement;
    expect(el.className).toContain('bg-yellow-100');
  });
});

describe('DetailLoading', () => {
  it('renders a spinner element', () => {
    const { container } = render(<DetailLoading />);
    expect(container.querySelector('.animate-spin')).toBeTruthy();
  });
});

describe('DetailError', () => {
  it('renders title and message', () => {
    render(<DetailError title="Not Found" message="The item was not found." />);
    expect(screen.getByText('Not Found')).toBeTruthy();
    expect(screen.getByText('The item was not found.')).toBeTruthy();
  });

  it('renders back button when onBack provided', () => {
    const onBack = vi.fn();
    render(<DetailError title="Err" message="msg" onBack={onBack} backLabel="Go back" />);
    fireEvent.click(screen.getByText('← Go back'));
    expect(onBack).toHaveBeenCalled();
  });

  it('does not render back button when onBack is omitted', () => {
    render(<DetailError title="Err" message="msg" />);
    expect(screen.queryByRole('button')).toBeNull();
  });
});

describe('DetailShell', () => {
  it('renders children', () => {
    render(<DetailShell backLabel="Back"><span>Content</span></DetailShell>);
    expect(screen.getByText('Content')).toBeTruthy();
  });

  it('renders back anchor when backHref provided', () => {
    render(<DetailShell backHref="/list" backLabel="All Items"><span /></DetailShell>);
    const link = screen.getByText('← All Items') as HTMLAnchorElement;
    expect(link.tagName).toBe('A');
    expect(link.href).toContain('/list');
  });

  it('renders back button when onBack provided', () => {
    const onBack = vi.fn();
    render(<DetailShell onBack={onBack} backLabel="Prev"><span /></DetailShell>);
    const btn = screen.getByText('← Prev');
    fireEvent.click(btn);
    expect(onBack).toHaveBeenCalled();
  });

  it('renders no back element when neither backHref nor onBack provided', () => {
    render(<DetailShell backLabel="Back"><span>child</span></DetailShell>);
    expect(screen.queryByRole('link')).toBeNull();
    expect(screen.queryByRole('button')).toBeNull();
  });
});
