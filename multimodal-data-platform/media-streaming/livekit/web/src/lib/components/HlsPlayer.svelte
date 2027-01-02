<script lang="ts">
  import PlayerPane from '$lib/components/PlayerPane.svelte';
  import fetchHlsPlaylistUrl from '$lib/utils/fetchHlsPlaylistUrl';
  import measureBarLatency from '$lib/utils/measureBarLatency';
  import Hls from 'hls.js';

  const RETRY_INTERVAL_MS = 2_000;

  let status = $state('Discovering playlist');
  let isPlaying = $state(false);
  let isAudioEnabled = $state(false);
  let latencySeconds = $state<number | null>(null);

  const playHls = (videoElement: HTMLVideoElement) => {
    let hls: Hls | undefined;
    let retryTimeoutId: ReturnType<typeof setTimeout> | undefined;
    let isCancelled = false;

    fetchHlsPlaylistUrl()
      .then((playlistUrl) => {
        if (isCancelled) return;

        if (!Hls.isSupported()) {
          videoElement.src = playlistUrl;
          return;
        }

        hls = new Hls();

        hls.on(Hls.Events.MANIFEST_PARSED, () => {
          status = 'Playing segments from RustFS';
          isPlaying = true;
          void videoElement.play();
        });

        hls.on(Hls.Events.ERROR, (_event, data) => {
          if (data.fatal) {
            status = 'Playlist not ready yet, retrying';
            isPlaying = false;
            retryTimeoutId = setTimeout(() => hls?.loadSource(playlistUrl), RETRY_INTERVAL_MS);
          }
        });

        hls.attachMedia(videoElement);
        hls.loadSource(playlistUrl);
      })
      .catch((error: unknown) => {
        status = `Failed to discover playlist: ${String(error)}`;
      });

    return () => {
      isCancelled = true;
      clearTimeout(retryTimeoutId);
      hls?.destroy();
    };
  };
</script>

<!-- Browsers block autoplay with sound until a user gesture, so playback starts muted -->
<PlayerPane
  title="HLS"
  subtitle="Egress transcodes to H.264/AAC, writes 2 s segments to RustFS, hls.js plays them"
  {status}
  {isPlaying}
  {latencySeconds}
  {isAudioEnabled}
  onToggleAudio={() => (isAudioEnabled = !isAudioEnabled)}
>
  <video
    autoplay
    playsinline
    muted={!isAudioEnabled}
    {@attach playHls}
    {@attach measureBarLatency((seconds) => (latencySeconds = seconds))}
  ></video>
</PlayerPane>

<style>
  video {
    width: 100%;
    height: 100%;
  }
</style>
