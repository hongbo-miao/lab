import type { DictationStatus, DictationTranscript } from '$lib/types/dictation';
import { emit } from '@tauri-apps/api/event';
import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { cleanup, fireEvent, render, screen } from '@testing-library/svelte';
import { tick } from 'svelte';
import { vi } from 'vitest';
import App from './App.svelte';

const renderApp = (status: DictationStatus | Promise<DictationStatus>) => {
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

  test('download the models', async () => {
    const onCommand = renderApp({ kind: 'needsModels', bytes: 2_045_399_680, error: 'The download was interrupted' });
    expect((await screen.findByRole('alert')).textContent).toBe('The download was interrupted');
    await fireEvent.click(screen.getByRole('button', { name: 'Download models (2046 MB)' }));
    expect(onCommand).toHaveBeenCalledExactlyOnceWith('download_models', {});
  });

  test('keep a newer status than the first reply', async () => {
    let reply: (status: DictationStatus) => void = () => undefined;
    const initialStatus = new Promise<DictationStatus>((resolve) => {
      reply = resolve;
    });
    renderApp(initialStatus);
    await tick();
    await emit('status', { kind: 'needsModels', bytes: 2_045_399_680, error: null } satisfies DictationStatus);
    reply({ kind: 'loading' });
    await initialStatus;
    await tick();
    expect(await screen.findByRole('button', { name: 'Download models (2046 MB)' })).toBeTruthy();
  });

  test('show the words while speaking', async () => {
    renderApp({ kind: 'ready', error: null });
    await screen.findByText(/^Hold the shortcut/);
    await emit('status', { kind: 'recording', level: 0.1, text: 'Hello' } satisfies DictationStatus);
    expect(await screen.findByText('Hello')).toBeTruthy();
  });

  test('show and copy a transcript', async () => {
    const onCommand = renderApp({ kind: 'ready', error: null });
    await screen.findByText(/^Hold the shortcut/);
    const transcript: DictationTranscript = {
      text: 'Send the report to David by Friday.',
      spokenText: 'Send the report to Anna, no, to David by Friday.',
      audioSeconds: 2,
      transcribeSeconds: 0.1,
    };
    await emit('transcript', transcript);
    expect(await screen.findByText('Send the report to David by Friday.')).toBeTruthy();
    expect(screen.getByText('You said: Send the report to Anna, no, to David by Friday.')).toBeTruthy();
    await fireEvent.click(screen.getByRole('button', { name: 'Copy' }));
    expect(onCommand).toHaveBeenCalledExactlyOnceWith('copy_text', { text: 'Send the report to David by Friday.' });
  });
});
