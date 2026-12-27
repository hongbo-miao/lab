import { Music2 } from 'lucide-react';
import { useAudio } from 'react-use';
import '@/shared/components/AudioPlayer.css';

interface Props {
  audioSrc: string;
}

function AudioPlayer(props: Props) {
  const { audioSrc } = props;
  const [audioElement, audioState, audioControls] = useAudio({
    src: audioSrc,
    preload: 'none',
  });

  const onTogglePlay = () => {
    if (audioState.paused) {
      audioControls.play();
    } else {
      audioControls.pause();
    }
  };

  return (
    <>
      {audioElement}
      <button
        className="hm-play-button"
        type="button"
        onClick={onTogglePlay}
        aria-label={audioState.paused ? 'Play music' : 'Pause music'}
      >
        <Music2
          className={audioState.paused ? 'hm-musical-note' : 'hm-musical-note hm-musical-note-playing'}
          size={22}
          strokeWidth={2}
          aria-hidden="true"
        />
      </button>
    </>
  );
}

export default AudioPlayer;
