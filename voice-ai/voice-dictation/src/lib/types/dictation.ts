export type DictationStatus =
  | { kind: 'needsModels'; bytes: number; error: string | null }
  | { kind: 'downloading'; progress: number }
  | { kind: 'loading' }
  | { kind: 'ready'; error: string | null }
  | { kind: 'recording'; level: number; text: string }
  | { kind: 'transcribing'; text: string };

export type DictationTranscript = {
  text: string;
  spokenText: string;
  audioSeconds: number;
  transcribeSeconds: number;
};
