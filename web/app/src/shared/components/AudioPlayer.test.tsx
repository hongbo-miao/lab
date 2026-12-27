import { fireEvent, render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import HmAudioPlayer from '@/shared/components/AudioPlayer';

describe('AudioPlayer', () => {
  test('play music when clicking the note', () => {
    const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue();
    render(<HmAudioPlayer audioSrc="music.mp3" />);
    fireEvent.click(screen.getByRole('button', { name: 'Play music' }));
    expect(play).toHaveBeenCalledTimes(1);
  });
});
