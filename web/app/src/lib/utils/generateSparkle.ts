import random from '$lib/utils/random';

const SPARKLE_COLOR = '#FFC700';

export type SparkleData = {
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

const generateSparkle = (): SparkleData => {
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
