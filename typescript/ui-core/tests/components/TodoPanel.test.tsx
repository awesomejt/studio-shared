// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { TodoPanel } from '../../src/components/TodoPanel';

afterEach(() => cleanup());

const baseTodos = [
  { id: 1, title: 'Write tests', is_completed: false, entity_id: 10 },
  { id: 2, title: 'Deploy changes', is_completed: true, entity_id: 10 },
];

describe('TodoPanel', () => {
  it('renders the panel title', () => {
    render(
      <TodoPanel
        title="My Entity"
        todos={[]}
        onCreate={vi.fn()}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    expect(screen.getByText(/To-Do — My Entity/)).toBeTruthy();
  });

  it('shows loading state', () => {
    render(
      <TodoPanel
        title="T"
        todos={[]}
        isLoading
        onCreate={vi.fn()}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    expect(screen.getByText('Loading…')).toBeTruthy();
  });

  it('shows error state', () => {
    render(
      <TodoPanel
        title="T"
        todos={[]}
        error={new Error('oops')}
        onCreate={vi.fn()}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    expect(screen.getByText(/Failed to load to-dos/)).toBeTruthy();
  });

  it('renders todo list with completed state', () => {
    render(
      <TodoPanel
        title="T"
        todos={baseTodos}
        onCreate={vi.fn()}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    expect(screen.getByText('Write tests')).toBeTruthy();
    expect(screen.getByText('Deploy changes')).toBeTruthy();

    const checkboxes = screen.getAllByRole('checkbox');
    expect((checkboxes[0] as HTMLInputElement).checked).toBe(false);
    expect((checkboxes[1] as HTMLInputElement).checked).toBe(true);
  });

  it('calls onCreate with trimmed title', async () => {
    const onCreate = vi.fn().mockResolvedValue(undefined);
    render(
      <TodoPanel
        title="T"
        todos={[]}
        onCreate={onCreate}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    const input = screen.getByPlaceholderText('Add a task...');
    fireEvent.change(input, { target: { value: '  New task  ' } });
    fireEvent.click(screen.getByText('Add'));
    await vi.waitFor(() => expect(onCreate).toHaveBeenCalledWith('New task'));
  });

  it('calls onToggle when checkbox changes', () => {
    const onToggle = vi.fn();
    render(
      <TodoPanel
        title="T"
        todos={baseTodos}
        onCreate={vi.fn()}
        onToggle={onToggle}
        onDelete={vi.fn()}
      />,
    );
    fireEvent.click(screen.getAllByRole('checkbox')[0]);
    expect(onToggle).toHaveBeenCalledWith(1, true);
  });

  it('calls onDelete when delete button clicked', () => {
    const onDelete = vi.fn();
    render(
      <TodoPanel
        title="T"
        todos={baseTodos}
        onCreate={vi.fn()}
        onToggle={vi.fn()}
        onDelete={onDelete}
      />,
    );
    fireEvent.click(screen.getAllByLabelText('Delete')[0]);
    expect(onDelete).toHaveBeenCalledWith(1);
  });

  it('does not call onCreate when input is blank', () => {
    const onCreate = vi.fn();
    render(
      <TodoPanel
        title="T"
        todos={[]}
        onCreate={onCreate}
        onToggle={vi.fn()}
        onDelete={vi.fn()}
      />,
    );
    fireEvent.click(screen.getByText('Add'));
    expect(onCreate).not.toHaveBeenCalled();
  });
});
