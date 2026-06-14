import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    // Component tests live in tests/components/ and need jsdom.
    // Non-component tests (client, enums, duration) run in node.
    // Vitest allows per-file environment overrides via the @vitest-environment docblock.
    environment: 'node',
    include: ['tests/**/*.test.ts', 'tests/**/*.test.tsx'],
  },
});
