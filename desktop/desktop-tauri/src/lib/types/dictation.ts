export type DictationStatus =
  | { kind: 'needsModel'; error: string | null }
  | { kind: 'downloading'; progress: number }
  | { kind: 'loading' }
  | { kind: 'ready'; error: string | null }
  | { kind: 'recording'; level: number; text: string }
  | { kind: 'transcribing'; text: string };

export type DictationTranscript = {
  text: string;
  audioSeconds: number;
  transcribeSeconds: number;
};
