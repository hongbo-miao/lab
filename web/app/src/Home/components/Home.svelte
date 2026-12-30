<script lang="ts">
  import config from '@/config';
  import springWaltzMp3 from '@/Home/audio/spring-waltz.mp3';
  import HmFooter from '@/Home/components/Footer.svelte';
  import HmThemeToggleButton from '@/Home/components/ThemeToggleButton.svelte';
  import hatPng from '@/Home/images/hat.png';
  import magicPng from '@/Home/images/magic.png';
  import HmAudioPlayer from '@/shared/components/AudioPlayer.svelte';
  import HmSparkles from '@/shared/components/Sparkles.svelte';
  import '@/Home/components/Home.css';

  const name = 'Hongbo Miao';
  const bio = 'Making magic happen';
</script>

<div class="hm-home">
  <HmThemeToggleButton />
  <main class="hm-body">
    <div class="mx-auto hm-home-container">
      <div class="hm-name-container">
        <h1 class="hm-name">{name}</h1>
        <div class="hm-audio-player-wrapper">
          <HmAudioPlayer audioSrc={springWaltzMp3} />
        </div>
      </div>
      <HmSparkles>
        <a class="hm-bio-container" href={config.githubUrl} target="_blank" rel="noopener noreferrer">
          <img class="self-start" src={hatPng} height="26" width="26" alt="Magical Hat" />
          <div class="hm-bio">{bio}</div>
          <img class="self-start" src={magicPng} height="26" width="26" alt="Magic" />
        </a>
      </HmSparkles>
    </div>
  </main>
  <HmFooter />
</div>
