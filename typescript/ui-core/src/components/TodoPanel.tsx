import { useState } from 'react';
import type { TodoItem } from '../types/models';

interface TodoPanelProps {
  title: string;
  todos: TodoItem[];
  isLoading?: boolean;
  error?: Error | null;
  onCreate: (title: string) => void | Promise<void>;
  onToggle: (id: number, isCompleted: boolean) => void | Promise<void>;
  onDelete: (id: number) => void | Promise<void>;
}

export function TodoPanel({
  title,
  todos,
  isLoading,
  error,
  onCreate,
  onToggle,
  onDelete,
}: TodoPanelProps) {
  const [newTitle, setNewTitle] = useState('');
  const [isAdding, setIsAdding] = useState(false);

  const handleCreate = async () => {
    const trimmed = newTitle.trim();
    if (!trimmed) return;
    setIsAdding(true);
    try {
      await onCreate(trimmed);
      setNewTitle('');
    } finally {
      setIsAdding(false);
    }
  };

  return (
    <div className="bg-white shadow-sm ring-1 ring-gray-900/5 rounded-xl p-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">To-Do — {title}</h2>

      <div className="flex gap-2 mb-4">
        <input
          className="flex-1 rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900"
          placeholder="Add a task..."
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              void handleCreate();
            }
          }}
        />
        <button
          type="button"
          onClick={() => void handleCreate()}
          disabled={isAdding || !newTitle.trim()}
          className="rounded-md bg-indigo-700 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
        >
          Add
        </button>
      </div>

      {isLoading ? (
        <p className="text-sm text-gray-500">Loading…</p>
      ) : error ? (
        <p className="text-sm text-red-600">Failed to load to-dos.</p>
      ) : todos.length === 0 ? (
        <p className="text-sm text-gray-500">No to-dos yet.</p>
      ) : (
        <ul className="space-y-2">
          {todos.map((todo) => (
            <li
              key={todo.id}
              className="flex items-center justify-between rounded-md border border-gray-200 px-3 py-2"
            >
              <label className="flex items-center gap-2 text-sm text-gray-900 cursor-pointer">
                <input
                  type="checkbox"
                  checked={todo.is_completed}
                  onChange={(e) => void onToggle(todo.id, e.target.checked)}
                />
                <span className={todo.is_completed ? 'line-through text-gray-400' : ''}>
                  {todo.title}
                </span>
              </label>
              <button
                type="button"
                onClick={() => void onDelete(todo.id)}
                className="text-red-500 hover:text-red-700 text-xs ml-2"
                aria-label="Delete"
              >
                ✕
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
