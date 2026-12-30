<script lang="ts">
  import MusicalNote from '$lib/components/MusicalNote.svelte';

  type Props = {
    audioSrc: string;
  };

  const { audioSrc }: Props = $props();

  let audio: HTMLAudioElement;
  let isPaused = $state(true);

  const onTogglePlay = () => {
    if (isPaused) {
      void audio.play();
    } else {
      audio.pause();
    }
  };
</script>

<audio bind:this={audio} src={audioSrc} preload="none" bind:paused={isPaused}></audio>
<button class="play-button" type="button" onclick={onTogglePlay} aria-label={isPaused ? 'Play music' : 'Pause music'}>
  <MusicalNote isPlaying={!isPaused} />
</button>

<style>
  .play-button {
    color: #000;
    cursor: pointer;
    transition: color 0.3s ease;
  }

  :global(.dark) .play-button {
    color: #f6edff;
  }

  .play-button:hover,
  .play-button:focus {
    color: var(--gray);
  }
</style>
