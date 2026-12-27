import React from 'react';
import springWaltzMp3 from '@/Home/audio/spring-waltz.mp3';
import HmFooter from '@/Home/components/Footer';
import { ThemeToggleButton } from '@/Home/components/ThemeToggleButton';
import hatPng from '@/Home/images/hat.png';
import magicPng from '@/Home/images/magic.png';
import config from '@/config';
import HmAudioPlayer from '@/shared/components/AudioPlayer';
import HmSparkles from '@/shared/components/Sparkles';
import analytics from '@/shared/utils/analytics';
import '@/Home/components/Home.css';

function Home() {
  React.useEffect(() => {
    analytics.page();
  }, []);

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
              <img className="self-start" src={hatPng} height="26" width="26" alt="Magical Hat" />
              <div className="hm-bio">{bio}</div>
              <img className="self-start" src={magicPng} height="26" width="26" alt="Magic" />
            </a>
          </HmSparkles>
        </div>
      </main>
      <HmFooter />
    </div>
  );
}

export default Home;
