import random from '@/shared/utils/random';

type Callback = () => void;

const startRandomInterval = (callback: Callback, minDelay: number, maxDelay: number): Callback => {
  let timeoutId = 0;
  const handleTick = (): void => {
    timeoutId = window.setTimeout(
      () => {
        callback();
        handleTick();
      },
      random(minDelay, maxDelay),
    );
  };
  handleTick();
  return (): void => {
    window.clearTimeout(timeoutId);
  };
};

export default startRandomInterval;
