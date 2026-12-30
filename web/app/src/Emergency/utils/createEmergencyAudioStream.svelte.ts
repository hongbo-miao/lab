export type EmergencyAudioStreamState = {
  isConnecting: boolean;
  isConnected: boolean;
  errorMessage: string | null;
  chunkCount: number;
};

type EmergencyAudioStream = {
  state: EmergencyAudioStreamState;
  connect: () => Promise<void>;
  disconnect: () => Promise<void>;
  close: () => Promise<void>;
};

const pcmSampleRateHz = 16000;
const pcmChannelCount = 1;
const initialBufferDelaySeconds = 0.5;
const maxBufferAheadSeconds = 2.0;

const createEmergencyAudioStream = (): EmergencyAudioStream => {
  const state = $state<EmergencyAudioStreamState>({
    isConnecting: false,
    isConnected: false,
    errorMessage: null,
    chunkCount: 0,
  });
  let transport: WebTransport | null = null;
  let audioContext: AudioContext | null = null;
  let nextPlaybackTime = 0;

  const ensureAudioContext = async (): Promise<AudioContext> => {
    let context = audioContext;
    if (context == null || context.state === 'closed') {
      context = new AudioContext({ sampleRate: pcmSampleRateHz });
      audioContext = context;
      nextPlaybackTime = context.currentTime;
    }

    if (context.state === 'suspended') {
      await context.resume();
    }

    return context;
  };

  const scheduleChunk = async (chunk: Uint8Array): Promise<void> => {
    const context = await ensureAudioContext();
    const int16 = new Int16Array(chunk.buffer, chunk.byteOffset, chunk.byteLength / 2);
    const float32 = new Float32Array(int16.length);

    for (let index = 0; index < int16.length; index += 1) {
      const sample = int16[index] / 32768;
      float32[index] = Math.max(-1, Math.min(1, sample));
    }

    const buffer = context.createBuffer(pcmChannelCount, float32.length, pcmSampleRateHz);
    buffer.copyToChannel(float32, 0);

    const source = context.createBufferSource();
    source.buffer = buffer;
    source.connect(context.destination);

    if (nextPlaybackTime === 0 || nextPlaybackTime < context.currentTime) {
      nextPlaybackTime = context.currentTime + initialBufferDelaySeconds;
    }

    const startTime = nextPlaybackTime;

    if (startTime - context.currentTime > maxBufferAheadSeconds) {
      console.warn(`Dropping chunk: buffer ahead by ${(startTime - context.currentTime).toFixed(2)} seconds`);
      return;
    }

    source.start(startTime);
    nextPlaybackTime = startTime + buffer.duration;

    source.onended = () => {
      if (context.currentTime > nextPlaybackTime + 0.5) {
        nextPlaybackTime = context.currentTime + initialBufferDelaySeconds;
      }
    };
  };

  const connect = async (): Promise<void> => {
    if (!('WebTransport' in window)) {
      state.errorMessage = 'WebTransport is not supported in this browser.';
      return;
    }

    Object.assign(state, { isConnecting: true, isConnected: false, errorMessage: null, chunkCount: 0 });

    const currentOrigin = window.location.origin;
    const defaultSecureOrigin = currentOrigin.replace('http://', 'https://');
    const defaultWebTransportOrigin = defaultSecureOrigin.replace(/:\d+$/, ':36148');
    const serverUrl = `${defaultWebTransportOrigin}/emergency-audio-stream/lincoln.fire`;

    try {
      const webTransport = new WebTransport(serverUrl);
      transport = webTransport;

      await webTransport.ready;

      state.isConnecting = false;
      state.isConnected = true;

      const reader = webTransport.incomingUnidirectionalStreams.getReader();

      while (true) {
        const { value: stream, done } = await reader.read();
        if (done || !stream) {
          break;
        }

        const streamReader = stream.getReader();
        let frameBuffer = new Uint8Array();

        while (true) {
          const { value: chunk, done: isStreamDone } = await streamReader.read();
          if (isStreamDone || !chunk) {
            break;
          }

          const newData = new Uint8Array(frameBuffer.length + chunk.length);
          newData.set(frameBuffer);
          newData.set(chunk, frameBuffer.length);
          frameBuffer = newData;

          while (frameBuffer.length >= 4) {
            const frameLength = new DataView(frameBuffer.buffer, frameBuffer.byteOffset, 4).getUint32(0, true);

            if (frameBuffer.length >= 4 + frameLength) {
              const pcmChunk = frameBuffer.slice(4, 4 + frameLength);
              frameBuffer = frameBuffer.slice(4 + frameLength);

              await scheduleChunk(pcmChunk);
              state.chunkCount += 1;
            } else {
              break;
            }
          }
        }
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to connect to Lincoln Emergency audio stream.';
      Object.assign(state, { isConnecting: false, isConnected: false, errorMessage: message, chunkCount: 0 });
      transport = null;
    }
  };

  const close = async (): Promise<void> => {
    if (transport) {
      try {
        transport.close();
      } catch {
        // intentionally ignore close errors during disconnect
      }
    }

    if (audioContext && audioContext.state !== 'closed') {
      await audioContext.close();
    }

    transport = null;
    audioContext = null;
    nextPlaybackTime = 0;
  };

  const disconnect = async (): Promise<void> => {
    state.isConnecting = false;
    state.isConnected = false;
    await close();
    state.chunkCount = 0;
  };

  return { state, connect, disconnect, close };
};

export default createEmergencyAudioStream;
