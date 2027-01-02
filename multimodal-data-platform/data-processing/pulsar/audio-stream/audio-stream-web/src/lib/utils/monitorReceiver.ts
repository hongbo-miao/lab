const STATS_INTERVAL_MS = 1000;

interface ReceiverDelays {
  jitterBufferMs: number;
  opusDecodeMs: number | null;
}

export function minimizeJitterBuffer(receiver: RTCRtpReceiver): void {
  const r = receiver as unknown as Record<string, number>;
  // jitterBufferTarget is the current standard; playoutDelayHint is the older alias
  if ('jitterBufferTarget' in r) {
    r['jitterBufferTarget'] = 0;
  } else if ('playoutDelayHint' in r) {
    r['playoutDelayHint'] = 0;
  }
}

export function monitorReceiver(receiver: RTCRtpReceiver, onMeasure: (delays: ReceiverDelays) => void): () => void {
  let previousJitterBufferDelay = 0;
  let previousEmittedCount = 0;
  let previousProcessingDelay = 0;

  const measure = async () => {
    const statsReport = await receiver.getStats();
    statsReport.forEach((report) => {
      if (report.type !== 'inbound-rtp') return;
      const inbound = report as RTCInboundRtpStreamStats;
      const jitterBufferDelay = inbound.jitterBufferDelay ?? 0;
      const emittedCount = inbound.jitterBufferEmittedCount ?? 0;
      const processingDelay = inbound.totalProcessingDelay ?? 0;
      const deltaJitterBufferDelay = jitterBufferDelay - previousJitterBufferDelay;
      const deltaEmittedCount = emittedCount - previousEmittedCount;
      const deltaProcessingDelay = processingDelay - previousProcessingDelay;
      previousJitterBufferDelay = jitterBufferDelay;
      previousEmittedCount = emittedCount;
      previousProcessingDelay = processingDelay;
      if (deltaEmittedCount <= 0) return;

      onMeasure({
        jitterBufferMs: Math.round((deltaJitterBufferDelay / deltaEmittedCount) * 1000),
        opusDecodeMs:
          inbound.totalProcessingDelay === undefined
            ? null
            : Math.max(0, Math.round(((deltaProcessingDelay - deltaJitterBufferDelay) / deltaEmittedCount) * 1000)),
      });
    });
  };

  const intervalId = setInterval(() => {
    measure().catch(() => undefined);
  }, STATS_INTERVAL_MS);

  return () => clearInterval(intervalId);
}
