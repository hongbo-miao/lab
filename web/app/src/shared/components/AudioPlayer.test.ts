import { fireEvent, render, screen } from '@testing-library/svelte';
import { vi } from 'vitest';
import HmAudioPlayer from '@/shared/components/AudioPlayer.svelte';

describe('AudioPlayer', () => {
  test('play music when clicking the note', async () => {
    const play = vi.spyOn(Audio.prototype, 'play').mockResolvedValue(undefined);
    render(HmAudioPlayer, { audioSrc: 'music.mp3' });
    await fireEvent.click(screen.getByRole('button', { name: 'Play music' }));
    expect(play).toHaveBeenCalledTimes(1);
  });
});
