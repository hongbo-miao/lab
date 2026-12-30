import type { DictationStatus } from '$lib/types/dictation';
import { emit } from '@tauri-apps/api/event';
import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { cleanup, render, screen } from '@testing-library/svelte';
import { tick } from 'svelte';
import Preview from './Preview.svelte';

describe('Preview', () => {
  afterEach(async () => {
    cleanup();
    await tick();
    clearMocks();
  });

  test('show the words while speaking', async () => {
    mockIPC(() => undefined, { shouldMockEvents: true });
    render(Preview);
    expect(await screen.findByText('Listening…')).toBeTruthy();
    await emit('status', { kind: 'recording', level: 0.1, text: 'Hello' } satisfies DictationStatus);
    expect(await screen.findByText('Hello')).toBeTruthy();
  });
});
