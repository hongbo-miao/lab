import AudioPlayer from '$lib/components/AudioPlayer.svelte';
import { fireEvent, render, screen } from '@testing-library/svelte';
import { vi } from 'vitest';

describe('AudioPlayer', () => {
  test('play music when clicking the note', async () => {
    const play = vi.spyOn(Audio.prototype, 'play').mockResolvedValue(undefined);
    render(AudioPlayer, { audioSrc: 'music.mp3' });
    await fireEvent.click(screen.getByRole('button', { name: 'Play music' }));
    expect(play).toHaveBeenCalledTimes(1);
  });
});
