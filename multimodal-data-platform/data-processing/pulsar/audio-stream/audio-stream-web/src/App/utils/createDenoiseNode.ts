// oxlint-disable-next-line import/default -- Vite adds the default export
import denoiseProcessorUrl from '@/App/worklets/denoiseProcessor?worker&url';

export async function loadDenoiseProcessor(audioContext: AudioContext): Promise<void> {
  await audioContext.audioWorklet.addModule(denoiseProcessorUrl);
}

export function createDenoiseNode(audioContext: AudioContext, denoiseStrength: number): AudioWorkletNode {
  return new AudioWorkletNode(audioContext, 'denoise', {
    channelCount: 1,
    channelCountMode: 'explicit',
    outputChannelCount: [1],
    processorOptions: { denoiseStrength },
  });
}
