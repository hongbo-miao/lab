import springWaltzMp3 from '@/Home/audio/spring-waltz.mp3';
import HmFooter from '@/Home/components/Footer';
import { ThemeToggleButton } from '@/Home/components/ThemeToggleButton';
import config from '@/config';
import HmAudioPlayer from '@/shared/components/AudioPlayer';
import HmSparkles from '@/shared/components/Sparkles';
import '@fontsource/sacramento/latin-400.css';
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
              <div className="hm-bio">{bio}</div>
            </a>
          </HmSparkles>
        </div>
      </main>
      <HmFooter />
    </div>
  );
}

export default Home;
