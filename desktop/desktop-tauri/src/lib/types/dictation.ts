export type DictationStatus =
  | { kind: 'needsModel'; error: string | null }
  | { kind: 'downloading'; progress: number }
  | { kind: 'loading' }
  | { kind: 'ready'; error: string | null }
  | { kind: 'recording'; level: number }
  | { kind: 'transcribing' };

export type DictationTranscript = {
  text: string;
  audioSeconds: number;
  transcribeSeconds: number;
};
