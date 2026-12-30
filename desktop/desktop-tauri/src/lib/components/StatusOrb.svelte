<script lang="ts">
  import type { DictationStatus } from '$lib/types/dictation';

  type Props = {
    status: DictationStatus;
  };

  const { status }: Props = $props();

  const LEVEL_GAIN = 4;
  const scale = $derived(status.kind === 'recording' ? 1 + Math.min(status.level * LEVEL_GAIN, 1) * 0.6 : 1);
</script>

<div class={['orb', status.kind]}>
  <div class="halo" style:transform={`scale(${scale})`}></div>
  <div class="core">
    <svg viewBox="0 0 24 24" width="36" height="36" aria-hidden="true">
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </svg>
  </div>
</div>

<style>
  .orb {
    position: relative;
    display: grid;
    place-items: center;
    width: 160px;
    height: 160px;
    color: var(--accent);
  }

  .orb.recording {
    color: var(--recording);
  }

  .halo,
  .core {
    grid-area: 1 / 1;
    border-radius: 50%;
  }

  .halo {
    width: 96px;
    height: 96px;
    background-color: currentcolor;
    opacity: 0.2;
    transition: transform 80ms linear;
  }

  .core {
    z-index: 1;
    display: grid;
    place-items: center;
    width: 88px;
    height: 88px;
    background-color: currentcolor;
  }

  svg {
    fill: none;
    stroke: #fff;
    stroke-width: 2;
    stroke-linecap: round;
  }

  @media (prefers-reduced-motion: no-preference) {
    .transcribing .halo {
      animation: breathe 900ms ease-in-out infinite alternate;
    }
  }

  @keyframes breathe {
    to {
      transform: scale(1.3);
    }
  }
</style>
