<script lang="ts">
  type Props = {
    isPlaying: boolean;
  };

  const { isPlaying }: Props = $props();
</script>

<svg class={['musical-note', isPlaying && 'playing']} viewBox="0 0 80 80" aria-hidden="true">
  <path
    d="M52.8 29.7C50.5 30.6 50.2 31.2 48.7 37.3L44 56.9C43.3 59.8 42.9 60.3 41.4 59.4C31.1 53.2 17.6 56.5 14.4 66.1C12.3 72.3 17.2 77.3 26.7 78.5C37.3 79.9 44.1 75.8 46 67.2L49.7 50.3C50.3 48 50.3 47.7 50.8 47.4C52.3 46.1 55.3 46.7 60.5 49.2C64.4 51.1 65.2 51.4 67.8 51.4C70.7 51.4 73.2 50.4 76.3 48.2C78.7 46.5 78.4 45.3 75.6 45C72 44.6 68.9 42.5 65.4 38.2C64.4 37 62.9 35.2 62.4 34.5C59.8 31 55.4 28.8 52.8 29.7Z"
  />
  <path
    class="heart heart-first"
    d="M22.1 28.1C19 29.1 17.7 32.5 19.1 35.5C20 37.1 23.1 40.2 26.5 42.5C28.1 43.5 28.6 43.4 32 40.6C36.3 37.2 38.1 34.4 37.5 32C36.3 27.8 32.4 26.6 29.3 29.5C28.3 30.5 27.8 30.5 26.8 29.5C25.1 28 23.7 27.6 22.1 28.1Z"
  />
  <path
    class="heart heart-second"
    d="M14.9 1.4C13.5 1.8 12.6 2.6 11.8 4.1C11 5.4 10.6 5.5 9.2 5C5.9 3.5 3 5.2 2.6 8.7C2.1 12.1 5.1 14.5 12.6 16.9C14.6 17.5 15.3 17.1 17.1 14.5C20.4 9.5 21.3 6.5 20.1 4.1C19.1 2.3 16.6 1 14.9 1.4Z"
  />
  <path
    class="heart heart-third"
    d="M39 0.6C35.4 1.9 34.5 5.5 36.6 9.5C40.4 16.5 40.9 16.9 44.9 15.4C51.8 12.9 54.4 10.4 53.4 7C52.5 3.7 49.9 2.7 46.5 4.1C45.4 4.6 45.1 4.4 44.2 2.9C42.9 0.8 40.9 -0.1 39 0.6Z"
  />
</svg>

<style>
  .musical-note {
    width: 20px;
    height: 20px;
    overflow: visible;
    fill: currentcolor;
  }

  :global(.dark) .musical-note {
    filter: drop-shadow(0 0 2px var(--neon-violet)) drop-shadow(0 0 6px var(--neon-violet));
  }

  .heart {
    opacity: 0;
  }

  :global(.dark) .heart {
    fill: #ff9fd0;
  }

  .playing .heart {
    opacity: 1;
  }

  @media (prefers-reduced-motion: no-preference) {
    .heart {
      animation: heart-blink 2s step-end infinite;
    }

    .playing .heart {
      animation: heart-first 4s step-end infinite;
    }

    .playing .heart-second {
      animation-name: heart-second;
    }

    .playing .heart-third {
      animation-name: heart-third;
    }
  }

  @keyframes heart-blink {
    0% {
      opacity: 0;
    }

    50% {
      opacity: 1;
    }
  }

  @keyframes heart-first {
    0% {
      opacity: 0;
    }

    25% {
      opacity: 1;
    }
  }

  @keyframes heart-second {
    0% {
      opacity: 0;
    }

    50% {
      opacity: 1;
    }
  }

  @keyframes heart-third {
    0% {
      opacity: 0;
    }

    75% {
      opacity: 1;
    }
  }
</style>
