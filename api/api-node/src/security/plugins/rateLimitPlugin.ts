import fastifyPlugin from 'fastify-plugin';
import Redis from 'ioredis';
import { BurstyRateLimiter, RateLimiterMemory, RateLimiterRedis } from 'rate-limiter-flexible';
import { getClientIp } from 'request-ip';

const BURST_POINTS_RATE = 2.5;
const BURST_DURATION_RATE = 10;

const POINTS = 300; // Number of points
const DURATION = 60; // Per 60 seconds
const IN_MEMORY_BLOCK_DURATION = 60; // If IP consume >= inMemoryBlockOnConsumed points, block it for 60 seconds in memory, so no requests go to Redis
const PROCESS_NUM = 1;

type Options = {
  redis: Redis;
  points?: number;
  duration?: number;
  burstPointsRate?: number;
  burstDurationRate?: number;
  inMemoryBlockDuration?: number;
  processNum?: number;
};

const rateLimitPlugin = fastifyPlugin<Options>(async (app, options) => {
  const {
    redis,
    points = POINTS,
    duration = DURATION,
    burstPointsRate = BURST_POINTS_RATE,
    burstDurationRate = BURST_DURATION_RATE,
    inMemoryBlockDuration = IN_MEMORY_BLOCK_DURATION,
    processNum = PROCESS_NUM,
  } = options;

  const memoryRateLimiter = new RateLimiterMemory({
    keyPrefix: 'memory',
    points: points / processNum,
    duration,
  });

  const redisRateLimiter = new RateLimiterRedis({
    keyPrefix: 'redis',
    storeClient: redis,
    points,
    duration,
    inMemoryBlockOnConsumed: points + 1,
    inMemoryBlockDuration,
    insuranceLimiter: memoryRateLimiter,
  });

  const burstMemoryRateLimiter = new RateLimiterMemory({
    keyPrefix: 'burstMemory',
    points: (points / processNum) * burstPointsRate,
    duration: duration * burstDurationRate,
  });

  const burstRedisRateLimiter = new RateLimiterRedis({
    keyPrefix: 'burstRedis',
    storeClient: redis,
    points: points * burstPointsRate,
    duration: duration * burstDurationRate,
    inMemoryBlockOnConsumed: points * burstPointsRate + 1,
    inMemoryBlockDuration,
    insuranceLimiter: burstMemoryRateLimiter,
  });

  const rateLimiter = new BurstyRateLimiter(redisRateLimiter, burstRedisRateLimiter);

  app.addHook('onRequest', async (request, reply) => {
    const ip = getClientIp(request.raw) || 'unknown';
    try {
      await rateLimiter.consume(ip);
    } catch {
      return reply.status(429).send('Sorry, too many requests, please try again later.');
    }
  });
});

export default rateLimitPlugin;
