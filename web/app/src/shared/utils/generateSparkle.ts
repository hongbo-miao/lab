import random from '@/shared/utils/random';

const SPARKLE_COLOR = '#FFC700';

export type Sparkle = {
  id: string;
  createdAt: number;
  color: string;
  size: number;
  style: {
    top: string;
    left: string;
  };
};

// Svelte throws on duplicate keys, so ids can't be random
let sparkleCount = 0;

const generateSparkle = (): Sparkle => {
  sparkleCount += 1;
  return {
    id: String(sparkleCount),
    createdAt: Date.now(),
    color: SPARKLE_COLOR,
    size: random(10, 20),
    style: {
      top: `${random(0, 100)}%`,
      left: `${random(0, 100)}%`,
    },
  };
};

export default generateSparkle;
