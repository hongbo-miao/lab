import decodeBarEpochSecond from '$lib/utils/decodeBarEpochSecond';
import type { Attachment } from 'svelte/attachments';

const SAMPLE_INTERVAL_MS = 100;

export default function measureBarLatency(
  onMeasure: (latencySeconds: number | null) => void,
): Attachment<HTMLVideoElement> {
  return (videoElement) => {
    const canvasElement = document.createElement('canvas');

    const intervalId = setInterval(() => {
      const remoteEpochSecond = decodeBarEpochSecond(videoElement, canvasElement);
      if (remoteEpochSecond == null) {
        onMeasure(null);
        return;
      }

      // The bar only resolves whole seconds, but the local clock advances
      // continuously, so comparing against it recovers sub-second precision: latency
      // grows smoothly until the next bar step is decoded, then drops back down.
      const latency = Date.now() / 1_000 - remoteEpochSecond;
      onMeasure(Math.round(latency * 10) / 10);
    }, SAMPLE_INTERVAL_MS);

    return () => clearInterval(intervalId);
  };
}
