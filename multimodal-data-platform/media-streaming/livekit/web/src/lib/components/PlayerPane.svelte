<script lang="ts">
  import type { Snippet } from 'svelte';

  type Props = {
    title: string;
    subtitle: string;
    status: string;
    isPlaying: boolean;
    latencySeconds: number | null;
    isAudioEnabled: boolean;
    onToggleAudio: () => void;
    children: Snippet;
  };

  const { title, subtitle, status, isPlaying, latencySeconds, isAudioEnabled, onToggleAudio, children }: Props =
    $props();
</script>

<section>
  <h2>{title}</h2>
  <p>{subtitle}</p>

  <div class="screen">
    {@render children()}
  </div>

  <dl>
    <dt>Status</dt>
    <dd>
      <span class={['indicator', { playing: isPlaying }]}>{isPlaying ? '●' : '○'}</span>
      {status}
    </dd>
    <dt>Latency</dt>
    <dd>{latencySeconds === null ? '—' : `${latencySeconds.toFixed(1)} s behind live`}</dd>
  </dl>

  <button type="button" onclick={onToggleAudio}>{isAudioEnabled ? 'Mute audio' : 'Enable audio'}</button>
</section>

<style>
  section {
    padding: 16px;
    border: 1px solid #d0d0d0;
    border-radius: 8px;
  }

  h2 {
    margin: 0 0 4px;
  }

  p {
    margin: 0 0 12px;
    color: #666;
  }

  .screen {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
    aspect-ratio: 16 / 9;
    overflow: hidden;
    background: #000;
    border: 1px solid #d0d0d0;
  }

  dl {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 4px 12px;
    margin: 12px 0;
  }

  dt {
    color: #666;
  }

  dd {
    margin: 0;
  }

  .indicator {
    color: #a06000;
  }

  .indicator.playing {
    color: #0a7d28;
  }

  button {
    padding: 6px 12px;
  }
</style>
