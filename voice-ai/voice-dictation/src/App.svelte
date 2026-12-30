<script lang="ts">
  import StatusOrb from '$lib/components/StatusOrb.svelte';
  import TranscriptList from '$lib/components/TranscriptList.svelte';
  import type { DictationStatus, DictationTranscript } from '$lib/types/dictation';
  import { invoke } from '@tauri-apps/api/core';
  import { listen } from '@tauri-apps/api/event';

  const shortcut = navigator.userAgent.includes('Mac') ? '⌥ ⇧ Space' : 'Alt + Shift + Space';

  let status = $state.raw<DictationStatus>({ kind: 'loading' });
  let transcripts = $state.raw<DictationTranscript[]>([]);

  let copyError = $state('');

  const message = $derived.by(() => {
    switch (status.kind) {
      case 'needsModels':
        return 'The models run on this computer, so your voice never leaves it.';
      case 'downloading':
        return `Downloading the models, ${Math.floor(status.progress * 100)}%`;
      case 'loading':
        return 'Loading the models…';
      case 'ready':
        return 'Hold the shortcut in any app and speak, or press it to start and again to finish. The text goes where your cursor is.';
      case 'recording':
        return 'Listening…';
      case 'transcribing':
        return 'Writing…';
    }
  });

  const copyText = async (text: string) => {
    try {
      await invoke('copy_text', { text });
      copyError = '';
    } catch (error) {
      copyError = String(error);
    }
  };

  $effect(() => {
    let hasStatusEvent = false;
    const unlisteners = [
      listen<DictationStatus>('status', ({ payload }) => {
        hasStatusEvent = true;
        status = payload;
      }),
      listen<DictationTranscript>('transcript', ({ payload }) => {
        transcripts = [payload, ...transcripts];
      }),
    ];
    // Ask only after listening, so that no change in between is missed
    void Promise.all(unlisteners).then(async () => {
      const initialStatus = await invoke<DictationStatus>('get_status');
      if (!hasStatusEvent) status = initialStatus;
    });
    return () => {
      for (const unlistener of unlisteners) void unlistener.then((unlisten) => unlisten());
    };
  });
</script>

<main>
  <StatusOrb {status} />
  <kbd>{shortcut}</kbd>
  <p class="message" role="status">{message}</p>
  {#if status.kind === 'needsModels'}
    <button type="button" onclick={() => invoke('download_models')}>
      Download models ({Math.ceil(status.bytes / 1e6)} MB)
    </button>
  {:else if status.kind === 'downloading'}
    <progress value={status.progress} aria-label="Download progress"></progress>
  {/if}
  {#if 'error' in status && status.error}
    <p class="error" role="alert">{status.error}</p>
  {/if}
  {#if copyError}
    <p class="error" role="alert">{copyError}</p>
  {/if}
  {#if 'text' in status && status.text}
    <p class="preview">{status.text}</p>
  {/if}
  <section aria-label="Transcripts">
    <TranscriptList {transcripts} onCopy={copyText} />
  </section>
</main>

<style>
  main {
    display: flex;
    flex-direction: column;
    gap: 12px;
    align-items: center;
    height: 100vh;
    padding: 16px;
    user-select: none;
  }

  kbd {
    padding: 4px 10px;
    font: inherit;
    font-weight: 600;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-bottom-width: 2px;
    border-radius: 6px;
  }

  .message,
  .error {
    max-width: 320px;
    margin: 0;
    line-height: 1.5;
    text-align: center;
  }

  .preview {
    align-self: stretch;
    margin: 0;
    font-size: 16px;
    line-height: 1.5;
    overflow-wrap: anywhere;
  }

  .message {
    color: var(--text-muted);
  }

  .error {
    color: var(--error);
  }

  button {
    padding: 8px 14px;
    font: inherit;
    color: #fff;
    cursor: pointer;
    background-color: var(--accent);
    border: none;
    border-radius: 8px;
  }

  progress {
    width: 240px;
    accent-color: var(--accent);
  }

  section {
    flex: 1;
    align-self: stretch;
    min-height: 0;
    overflow-y: auto;
  }
</style>
