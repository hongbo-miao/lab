import Fastify from 'fastify';
import MockedRedis from 'ioredis-mock';
import rateLimitPlugin from './rateLimitPlugin.js';

describe('rateLimitPlugin', () => {
  const app = Fastify();
  app.register(rateLimitPlugin, {
    redis: new MockedRedis(),
    points: 2, // Number of points
    duration: 60, // Per 60 seconds
    burstPointsRate: 1.5,
    burstDurationRate: 10,
  });
  app.get('/', async () => 'Hello, World!');

  afterAll(() => app.close());

  test('should limit rate', async () => {
    // 2 requests consumed by rate limiter, then 3 by burst rate limiter
    for (let i = 0; i < 5; i += 1) {
      const response = await app.inject('/');
      expect(response.statusCode).toBe(200);
    }

    const response = await app.inject('/');
    expect(response.statusCode).toBe(429);
    expect(response.body).toBe('Sorry, too many requests, please try again later.');
  });
});
