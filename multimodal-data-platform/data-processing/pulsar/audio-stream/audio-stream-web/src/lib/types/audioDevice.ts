import type { RemoteAudioTrack, RemoteTrackPublication } from 'livekit-client';

export interface AudioDevice {
  id: string;
  publication: RemoteTrackPublication;
  track: RemoteAudioTrack | undefined;
}
