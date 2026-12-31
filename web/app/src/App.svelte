<script lang="ts">
  import springWaltzMp3 from '$lib/assets/audio/spring-waltz.mp3';
  import hatPng from '$lib/assets/images/hat.png';
  import magicPng from '$lib/assets/images/magic.png';
  import AudioPlayer from '$lib/components/AudioPlayer.svelte';
  import Footer from '$lib/components/Footer.svelte';
  import Sparkles from '$lib/components/Sparkles.svelte';
  import ThemeToggleButton from '$lib/components/ThemeToggleButton.svelte';
  import config from '$lib/config';

  const name = 'Hongbo Miao';
  const bio = 'Making magic happen';
</script>

<div class="home">
  <ThemeToggleButton />
  <main class="body">
    <div class="mx-auto home-container">
      <div class="name-container">
        <h1 class="name">{name}</h1>
        <div class="audio-player-wrapper">
          <AudioPlayer audioSrc={springWaltzMp3} />
        </div>
      </div>
      <Sparkles>
        <a class="bio-container" href={config.githubUrl} target="_blank" rel="noopener noreferrer">
          <img class="self-start" src={hatPng} height="26" width="26" alt="Magical Hat" />
          <div class="bio">{bio}</div>
          <img class="self-start" src={magicPng} height="26" width="26" alt="Magic" />
        </a>
      </Sparkles>
    </div>
  </main>
  <Footer />
</div>

<style>
  .home {
    display: flex;
    flex-direction: column;
    height: 100%;
  }

  .body {
    display: flex;
    height: 100%;
  }

  .home-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
  }

  .name-container {
    display: flex;
    padding: 0 0 0 12px;
  }

  .name {
    margin: 0.67em 0;
    font-size: 45px;
    line-height: 1.15;
    font-weight: 700;
    color: hsl(221deg 14% 21% / 100%);
    text-transform: uppercase;
  }

  :global(.dark) .name {
    color: #fff0f8;
    text-shadow:
      0 0 4px var(--neon-pink),
      0 0 12px var(--neon-pink),
      0 0 28px var(--neon-pink),
      0 0 56px var(--neon-pink);
  }

  @media (prefers-reduced-motion: no-preference) {
    :global(.dark) .name {
      animation: neon-turn-on 1200ms linear;
    }
  }

  @keyframes neon-turn-on {
    0%,
    45% {
      opacity: 0.35;
    }

    20%,
    35%,
    65%,
    100% {
      opacity: 1;
    }
  }

  .audio-player-wrapper {
    position: relative;
  }

  .bio-container {
    display: flex;
    font-size: 1.5rem;
    color: var(--black);
    white-space: nowrap;
  }

  @media screen and (prefers-reduced-motion: reduce) {
    .bio {
      margin: 0 10px;
      color: var(--black);
      transition: none;
    }
  }

  .bio {
    margin: 0 10px;
    color: var(--black);
    transition: opacity 0.3s ease;
  }

  :global(.dark) .bio {
    text-shadow:
      0 0 3px var(--neon-cyan),
      0 0 10px var(--neon-cyan),
      0 0 24px var(--neon-cyan);
  }

  .bio:hover,
  .bio:focus {
    opacity: 0.7;
  }
</style>
