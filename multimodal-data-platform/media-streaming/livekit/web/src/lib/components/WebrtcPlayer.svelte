<script lang="ts">
  import PlayerPane from '$lib/components/PlayerPane.svelte';
  import fetchConnectionConfig from '$lib/utils/fetchConnectionConfig';
  import measureBarLatency from '$lib/utils/measureBarLatency';
  import { type RemoteTrack, type RemoteTrackPublication, Room, RoomEvent, Track } from 'livekit-client';
  import type { Attachment } from 'svelte/attachments';

  const room = new Room();

  let isConnected = $state(false);
  let connectionError = $state<string | null>(null);
  let publications = $state.raw<RemoteTrackPublication[]>([]);
  let isAudioEnabled = $state(false);
  let latencySeconds = $state<number | null>(null);

  const videoTrack = $derived(publications.find(({ source }) => source === Track.Source.Camera)?.track);
  const audioPublications = $derived(publications.filter(({ kind }) => kind === Track.Kind.Audio));

  const status = $derived.by(() => {
    if (connectionError !== null) return connectionError;
    if (!isConnected) return 'Connecting';
    return videoTrack ? 'Subscribed to track' : 'Connected, waiting for the video track';
  });

  const updatePublications = () => {
    publications = [...room.remoteParticipants.values()]
      .flatMap((participant) => [...participant.trackPublications.values()] as RemoteTrackPublication[])
      .filter(({ track }) => track !== undefined);
  };

  const attachTrack =
    (track: RemoteTrack | undefined): Attachment<HTMLMediaElement> =>
    (element) => {
      track?.attach(element);
      return () => track?.detach(element);
    };

  $effect(() => {
    room.on(RoomEvent.TrackSubscribed, updatePublications).on(RoomEvent.TrackUnsubscribed, updatePublications);

    fetchConnectionConfig()
      .then(({ livekitUrl, token }) => room.connect(livekitUrl, token))
      .then(() => {
        isConnected = true;
      })
      .catch((error: unknown) => {
        connectionError = String(error);
      });

    return () => {
      room.removeAllListeners();
      void room.disconnect();
    };
  });

  $effect(() => {
    for (const publication of audioPublications) publication.setEnabled(isAudioEnabled);
  });

  const toggleAudio = () => {
    isAudioEnabled = !isAudioEnabled;
    // Browsers only play audio after a user gesture
    if (isAudioEnabled) void room.startAudio();
  };
</script>

<PlayerPane
  title="WebRTC"
  subtitle="Subscribed straight from the LiveKit SFU, no transcode, no segments"
  {status}
  isPlaying={videoTrack !== undefined}
  {latencySeconds}
  {isAudioEnabled}
  onToggleAudio={toggleAudio}
>
  {#if isConnected}
    <video
      autoplay
      playsinline
      muted
      {@attach attachTrack(videoTrack)}
      {@attach measureBarLatency((seconds) => (latencySeconds = seconds))}
    ></video>
    {#each audioPublications as publication (publication.trackSid)}
      <audio {@attach attachTrack(publication.track)}></audio>
    {/each}
  {:else}
    <span>No signal</span>
  {/if}
</PlayerPane>

<style>
  video {
    width: 100%;
    height: 100%;
  }

  span {
    color: #888;
  }
</style>
