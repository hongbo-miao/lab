import { TbHeartFilled, TbMusic } from 'react-icons/tb';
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
        className={audioState.paused ? 'hm-play-button' : 'hm-play-button hm-playing'}
        type="button"
        onClick={onTogglePlay}
        aria-label={audioState.paused ? 'Play music' : 'Pause music'}
      >
        <TbMusic className="hm-musical-note" aria-hidden="true" />
        <TbHeartFilled className="hm-heart" aria-hidden="true" />
        <TbHeartFilled className="hm-heart" aria-hidden="true" />
        <TbHeartFilled className="hm-heart" aria-hidden="true" />
      </button>
    </>
  );
}

export default AudioPlayer;
