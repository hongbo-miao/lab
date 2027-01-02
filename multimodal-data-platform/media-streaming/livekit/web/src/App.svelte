<script lang="ts">
  import HlsPlayer from '$lib/components/HlsPlayer.svelte';
  import WebrtcPlayer from '$lib/components/WebrtcPlayer.svelte';
</script>

<main>
  <h1>LiveKit: WebRTC vs HLS</h1>
  <p>
    One publisher sends a single audio track (a 440&nbsp;Hz tone that beeps every second) and a single video track (a
    bar that steps once per second). Both panes below carry that same pair of tracks, delivered two different ways.
  </p>
  <p>
    The bar position encodes the wall-clock second the frame was drawn, so each pane decodes it and reports how far
    behind live it is. Expect up to ~300&nbsp;ms for WebRTC and ~5-30&nbsp;s for HLS.
  </p>
  <div class="players">
    <WebrtcPlayer />
    <HlsPlayer />
  </div>
</main>

<style>
  main {
    max-width: 1600px;
    padding: 24px;
    margin: 0 auto;
    font-family: monospace;
  }

  h1 {
    margin-bottom: 4px;
  }

  p {
    margin-top: 0;
    color: #666;
  }

  .players {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
    gap: 24px;
    margin-top: 24px;
  }
</style>
