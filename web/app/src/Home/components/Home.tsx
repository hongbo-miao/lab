import { IconComet } from '@tabler/icons-react';
import springWaltzMp3 from '@/Home/audio/spring-waltz.mp3';
import HmFooter from '@/Home/components/Footer';
import { ThemeToggleButton } from '@/Home/components/ThemeToggleButton';
import HmTopHatIcon from '@/Home/components/TopHatIcon';
import config from '@/config';
import HmAudioPlayer from '@/shared/components/AudioPlayer';
import HmSparkles from '@/shared/components/Sparkles';
import '@/Home/components/Home.css';

function Home() {
  // Static content instead of auth-based data
  const name = 'Hongbo Miao';
  const bio = 'Making magic happen';

  return (
    <div className="hm-home">
      <ThemeToggleButton />
      <main className="hm-body">
        <div className="mx-auto hm-home-container">
          <div className="hm-name-container">
            <h1 className="hm-name">{name}</h1>
            <div className="hm-audio-player-wrapper">
              <HmAudioPlayer audioSrc={springWaltzMp3} />
            </div>
          </div>
          <HmSparkles>
            <a className="hm-bio-container" href={config.githubUrl} target="_blank" rel="noopener noreferrer">
              <HmTopHatIcon className="hm-bio-icon" size={28} stroke={1.75} />
              <div className="hm-bio">{bio}</div>
              <IconComet className="hm-bio-icon -scale-x-100" size={28} stroke={1.75} aria-hidden="true" />
            </a>
          </HmSparkles>
        </div>
      </main>
      <HmFooter />
    </div>
  );
}

export default Home;
