<script lang="ts">
  import DeviceCard from '$lib/components/DeviceCard.svelte';
  import type { AudioDevice } from '$lib/types/audioDevice';
  import fetchConnectionConfig from '$lib/utils/fetchConnectionConfig';
  import { type RemoteAudioTrack, type RemoteTrackPublication, Room, RoomEvent, Track } from 'livekit-client';

  type Props = {
    onDisconnect: () => void;
  };

  const { onDisconnect }: Props = $props();

  const room = new Room();

  let isConnected = $state(false);
  let connectionError = $state<string | null>(null);
  let devices = $state.raw<AudioDevice[]>([]);
  let activeDeviceId = $state<string | null>(null);

  const uniqueDevices = $derived([...new Map(devices.map((device) => [device.id, device])).values()]);

  const updateDevices = () => {
    devices = [...room.remoteParticipants.values()]
      .flatMap((participant) => [...participant.trackPublications.values()] as RemoteTrackPublication[])
      .filter(({ source }) => source === Track.Source.Microphone)
      .map((publication) => ({
        id: publication.trackName.replace(/^audio-/, ''),
        publication,
        // LiveKit still has the old track here when it reports an unsubscribe
        track: publication.isSubscribed ? (publication.track as RemoteAudioTrack) : undefined,
      }));
    activeDeviceId ??= devices[0]?.id ?? null;
  };

  $effect(() => {
    room
      .on(RoomEvent.Connected, updateDevices)
      .on(RoomEvent.TrackPublished, updateDevices)
      .on(RoomEvent.TrackUnpublished, updateDevices)
      .on(RoomEvent.TrackSubscribed, updateDevices)
      .on(RoomEvent.TrackUnsubscribed, updateDevices)
      .on(RoomEvent.Disconnected, onDisconnect);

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
    for (const { id, publication } of devices) publication.setSubscribed(id === activeDeviceId);
  });
</script>

{#if connectionError !== null}
  <p>Error: {connectionError}</p>
{:else if !isConnected}
  <p>Connecting...</p>
{:else}
  <button type="button" onclick={onDisconnect}>Disconnect</button>
  {#if uniqueDevices.length === 0}
    <p>Waiting for audio tracks...</p>
  {:else}
    <div class="devices">
      {#each uniqueDevices as device (device.publication.trackSid)}
        <DeviceCard
          {room}
          deviceId={device.id}
          track={device.track}
          isActive={device.id === activeDeviceId}
          onSelect={() => (activeDeviceId = device.id)}
        />
      {/each}
    </div>
  {/if}
{/if}

<style>
  button {
    margin-bottom: 16px;
  }

  .devices {
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
  }
</style>
