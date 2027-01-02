let sharedAudioContext: AudioContext | null = null;

export default function getAudioContext(): AudioContext {
  if (!sharedAudioContext || sharedAudioContext.state === 'closed') {
    sharedAudioContext = new AudioContext({ sampleRate: 48000 });
  }
  return sharedAudioContext;
}
