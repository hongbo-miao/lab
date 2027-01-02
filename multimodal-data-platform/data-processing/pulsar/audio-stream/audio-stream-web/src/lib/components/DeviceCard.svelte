<script lang="ts">
  import { createDenoiseNode, loadDenoiseProcessor } from '$lib/utils/createDenoiseNode';
  import drawWaveform from '$lib/utils/drawWaveform';
  import getAudioContext from '$lib/utils/getAudioContext';
  import { minimizeJitterBuffer, monitorReceiver } from '$lib/utils/monitorReceiver';
  import { type RemoteAudioTrack, type Room, RoomEvent } from 'livekit-client';

  type Props = {
    room: Room;
    deviceId: string;
    track: RemoteAudioTrack | undefined;
    isActive: boolean;
    onSelect: () => void;
  };

  const { room, deviceId, track, isActive, onSelect }: Props = $props();

  const FAST_FOURIER_TRANSFORM_SIZE = 2048;
  const SOUND_PROPAGATION_MS = Math.round(1000 / 343);
  const MAX_TRANSCRIPT_LINES = 50;

  // The track prop is read again on every room update, and a derived value only changes with the track itself
  const currentTrack = $derived(track);

  let minRawLatencyMs = $state(Infinity);
  let latencyMs = $state<number | null>(null);
  let jitterBufferMs = $state<number | null>(null);
  let opusDecodeMs = $state<number | null>(null);
  let audioOutputLatencyMs = $state<number | null>(null);
  let transcriptLines = $state.raw<string[]>([]);
  let interimText = $state<string | null>(null);
  let isNoiseCancellationEnabled = $state(false);
  let isDenoiseReady = $state(false);
  let denoiseStrength = $state(0.8);

  const networkTransitMs = $derived(latencyMs === null ? null : Math.max(0, Math.round(minRawLatencyMs)) + latencyMs);
  const totalMs = $derived(
    networkTransitMs === null || jitterBufferMs === null || audioOutputLatencyMs === null
      ? null
      : networkTransitMs + jitterBufferMs + (opusDecodeMs ?? 0) + audioOutputLatencyMs + SOUND_PROPAGATION_MS,
  );
  const noiseCancellationStatus = $derived.by(() => {
    if (!isDenoiseReady) return 'loading…';
    return isNoiseCancellationEnabled ? 'on' : 'off';
  });

  const formatMs = (ms: number | null) => (ms === null ? '—' : `${ms}ms`);

  const handleTranscript = (data: { text: string; is_final?: boolean }) => {
    if (data.is_final === false) {
      interimText = data.text;
    } else {
      interimText = null;
      transcriptLines = [...transcriptLines, data.text].slice(-MAX_TRANSCRIPT_LINES);
    }
  };

  const handleAudioSequence = (data: { timestamp_ns: number }) => {
    const raw = Date.now() - data.timestamp_ns / 1_000_000;
    minRawLatencyMs = Math.min(minRawLatencyMs, raw);
    const sample = raw - minRawLatencyMs;
    latencyMs = Math.round(latencyMs === null ? sample : latencyMs * 0.95 + sample * 0.05);
  };

  $effect(() => {
    const handleData = (payload: Uint8Array, _participant: unknown, _kind: unknown, topic?: string) => {
      if (topic !== 'transcript' && topic !== 'audio-seq') return;
      const data = JSON.parse(new TextDecoder().decode(payload));
      if (data.device_id !== deviceId) return;
      if (topic === 'transcript') handleTranscript(data);
      else handleAudioSequence(data);
    };
    room.on(RoomEvent.DataReceived, handleData);
    return () => room.off(RoomEvent.DataReceived, handleData);
  });

  $effect(() => {
    if (!isActive) return;
    loadDenoiseProcessor(getAudioContext())
      .then(() => (isDenoiseReady = true))
      .catch((error: unknown) => console.error('Failed to load the denoise processor:', error));
  });

  const playTrack = (canvas: HTMLCanvasElement) => {
    const playingTrack = currentTrack;
    if (!playingTrack) return;

    const audioContext = getAudioContext();

    let stopMonitoring: (() => void) | undefined;
    if (playingTrack.receiver) {
      minimizeJitterBuffer(playingTrack.receiver);
      stopMonitoring = monitorReceiver(playingTrack.receiver, (delays) => {
        jitterBufferMs = delays.jitterBufferMs;
        opusDecodeMs = delays.opusDecodeMs ?? opusDecodeMs;
        audioOutputLatencyMs = Math.round((audioContext.outputLatency || audioContext.baseLatency) * 1000);
      });
    }

    const analyser = audioContext.createAnalyser();
    analyser.fftSize = FAST_FOURIER_TRANSFORM_SIZE;
    const denoiseNode = isNoiseCancellationEnabled ? createDenoiseNode(audioContext, denoiseStrength) : null;
    playingTrack.setAudioContext(audioContext);
    playingTrack.setWebAudioPlugins(denoiseNode ? [denoiseNode, analyser] : [analyser]);

    const audioElement = document.createElement('audio');
    playingTrack.attach(audioElement);

    const resumeAudio = () => {
      if (audioContext.state === 'suspended') audioContext.resume().catch(() => undefined);
    };
    audioContext.addEventListener('statechange', resumeAudio);
    resumeAudio();
    const stopDrawing = drawWaveform(canvas, analyser);

    return () => {
      stopMonitoring?.();
      stopDrawing();
      audioContext.removeEventListener('statechange', resumeAudio);
      playingTrack.detach(audioElement);
      denoiseNode?.port.postMessage('stop');
      playingTrack.setWebAudioPlugins([]);
    };
  };
</script>

{#if isActive}
  <div class="card active">
    <div class="header">
      <div class="controls">
        <span class="name">{deviceId}</span>
        <div class={['noise-cancellation', { enabled: isNoiseCancellationEnabled }]}>
          <button
            type="button"
            onclick={() => (isNoiseCancellationEnabled = !isNoiseCancellationEnabled)}
            disabled={!isDenoiseReady}
          >
            Noise cancellation: {noiseCancellationStatus}
          </button>
          {#if isDenoiseReady}
            <div class="strength">
              <input
                type="range"
                min={0}
                max={1}
                step={0.05}
                bind:value={denoiseStrength}
                disabled={!isNoiseCancellationEnabled}
                aria-label="Noise cancellation strength"
              />
              <span>{Math.round(denoiseStrength * 100)}%</span>
            </div>
          {/if}
        </div>
      </div>
      <div class="latencies">
        <span title="data channel transit time (floor + variance)">Network transit: {formatMs(networkTransitMs)}</span>
        <span title="WebRTC receiver jitter buffer delay">WebRTC jitter buffer: {formatMs(jitterBufferMs)}</span>
        <span title="Opus decode time (totalProcessingDelay - jitterBufferDelay); only available in Chrome">
          Opus decode: {formatMs(opusDecodeMs)}
        </span>
        <span title="Web Audio hardware output latency (AudioContext.outputLatency)">
          Speaker output latency: {formatMs(audioOutputLatencyMs)}
        </span>
        <span title="sound travel time from speaker to ear at 1 meter (343 m/s)">
          Sound propagation (1m): {formatMs(SOUND_PROPAGATION_MS)}
        </span>
        {#if totalMs !== null}
          <span class="total" title="total estimated latency from publish to ear">Total: {formatMs(totalMs)}</span>
        {/if}
      </div>
    </div>
    <canvas width={400} height={60} {@attach playTrack}></canvas>
    <div class="transcript">
      {#each transcriptLines as line}
        <div>{line}</div>
      {/each}
      {#if interimText}
        <div class="interim">{interimText}</div>
      {/if}
    </div>
  </div>
{:else}
  <button type="button" class="card" onclick={onSelect}>{deviceId}</button>
{/if}

<style>
  .card {
    box-sizing: content-box;
    width: 400px;
    padding: 8px;
    font: 12px monospace;
    color: #aaa;
    text-align: left;
    cursor: pointer;
    background: #111;
    border: 1px solid #555;
    border-radius: 4px;
  }

  .card.active {
    cursor: default;
    background: #0a1a0a;
    border: 2px solid #0a0;
  }

  button.card {
    display: flex;
    align-items: flex-start;
  }

  .header {
    display: flex;
    align-items: stretch;
    justify-content: space-between;
    margin-bottom: 4px;
  }

  .controls {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }

  .name {
    color: #0a0;
  }

  .noise-cancellation {
    display: inline-flex;
    flex-direction: column;
    align-self: flex-start;
    overflow: hidden;
    border: 1px solid #555;
    border-radius: 3px;
  }

  .noise-cancellation button {
    padding: 2px 8px;
    font-size: 11px;
    color: #aaa;
    cursor: pointer;
    background: #222;
    border: none;
  }

  .noise-cancellation button:disabled {
    cursor: wait;
  }

  .strength {
    display: flex;
    gap: 6px;
    align-items: center;
    padding: 2px 8px;
    background: #1a1a1a;
    border-top: 1px solid #555;
    opacity: 0.4;
  }

  .strength input {
    width: 100px;
    accent-color: #0a0;
  }

  .strength span {
    width: 28px;
    font-size: 10px;
    color: #888;
  }

  .noise-cancellation.enabled,
  .enabled .strength {
    border-color: #0a0;
  }

  .noise-cancellation.enabled button {
    color: #0a0;
    background: #040;
  }

  .enabled .strength {
    background: #040;
    opacity: 1;
  }

  .latencies {
    display: flex;
    flex-direction: column;
    gap: 2px;
    align-items: flex-end;
    font-size: 10px;
    color: #888;
  }

  .total {
    padding-top: 2px;
    margin-top: 2px;
    color: #aaa;
    border-top: 1px solid #444;
  }

  canvas {
    display: block;
    background: #000;
  }

  .transcript {
    max-height: 1000px;
    margin-top: 4px;
    overflow-y: auto;
    font-size: 11px;
  }

  .transcript div {
    margin-bottom: 8px;
  }

  .transcript .interim {
    font-style: italic;
    color: #555;
  }
</style>
