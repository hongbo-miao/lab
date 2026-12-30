<script lang="ts">
  import HmMusicalNote from '@/shared/components/MusicalNote.svelte';
  import '@/shared/components/AudioPlayer.css';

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

<audio
  bind:this={audio}
  src={audioSrc}
  preload="none"
  onplay={() => (isPaused = false)}
  onpause={() => (isPaused = true)}
></audio>
<button
  class={['hm-play-button', !isPaused && 'hm-playing']}
  type="button"
  onclick={onTogglePlay}
  aria-label={isPaused ? 'Play music' : 'Pause music'}
>
  <HmMusicalNote />
</button>
