import type { DictationStatus, DictationTranscript } from '$lib/types/dictation';
import { emit } from '@tauri-apps/api/event';
import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { cleanup, fireEvent, render, screen } from '@testing-library/svelte';
import { tick } from 'svelte';
import { vi } from 'vitest';
import App from './App.svelte';

const renderApp = (status: DictationStatus) => {
  const onCommand = vi.fn<(command: string, payload: unknown) => void>();
  mockIPC(
    (command, payload) => {
      if (command === 'get_status') return status;
      return onCommand(command, payload);
    },
    { shouldMockEvents: true },
  );
  render(App);
  return onCommand;
};

describe('App', () => {
  afterEach(async () => {
    cleanup();
    await tick();
    clearMocks();
  });

  test('download the speech model', async () => {
    const onCommand = renderApp({ kind: 'needsModel', error: 'The download was interrupted' });
    expect((await screen.findByRole('alert')).textContent).toBe('The download was interrupted');
    await fireEvent.click(screen.getByRole('button', { name: /^Download speech model/ }));
    expect(onCommand).toHaveBeenCalledExactlyOnceWith('download_model', {});
  });

  test('show and copy a transcript', async () => {
    const onCommand = renderApp({ kind: 'ready', error: null });
    await screen.findByText(/^Hold the shortcut/);
    const transcript: DictationTranscript = { text: 'Hello world', audioSeconds: 2, transcribeSeconds: 0.1 };
    await emit('transcript', transcript);
    expect(await screen.findByText('Hello world')).toBeTruthy();
    await fireEvent.click(screen.getByRole('button', { name: 'Copy' }));
    expect(onCommand).toHaveBeenCalledExactlyOnceWith('copy_text', { text: 'Hello world' });
  });
});
