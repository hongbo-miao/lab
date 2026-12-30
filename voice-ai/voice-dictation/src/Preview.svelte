<script lang="ts">
  import type { DictationStatus } from '$lib/types/dictation';
  import { listen } from '@tauri-apps/api/event';

  let status = $state.raw<DictationStatus>({ kind: 'loading' });

  const text = $derived('text' in status ? status.text : '');

  $effect(() => {
    const unlistener = listen<DictationStatus>('status', ({ payload }) => {
      status = payload;
    });
    return () => void unlistener.then((unlisten) => unlisten());
  });
</script>

<main class={status.kind}>
  <span class="dot"></span>
  <div class="words">
    <p>{text || 'Listening…'}</p>
  </div>
</main>

<style>
  :global(:root) {
    background-color: transparent;
  }

  main {
    display: flex;
    gap: 12px;
    align-items: center;
    height: 100vh;
    padding: 0 20px;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: 20px;
  }

  .dot {
    flex: none;
    width: 10px;
    height: 10px;
    background-color: var(--accent);
    border-radius: 50%;
  }

  .recording .dot {
    background-color: var(--recording);
  }

  /* Keeps the newest two lines in view */
  .words {
    display: flex;
    flex: 1;
    flex-direction: column;
    justify-content: flex-end;
    max-height: 48px;
    overflow: hidden;
  }

  p {
    margin: 0;
    font-size: 16px;
    line-height: 24px;
    overflow-wrap: anywhere;
  }
</style>
