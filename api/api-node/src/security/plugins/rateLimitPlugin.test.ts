import Fastify from 'fastify';
import MockedRedis from 'ioredis-mock';
import rateLimitPlugin from './rateLimitPlugin.js';

describe('rateLimitPlugin', () => {
  const app = Fastify();
  app.register(rateLimitPlugin, { redis: new MockedRedis(), max: 2 });
  app.register(async (instance) => {
    instance.get('/', async () => 'Hello, World!');
  });

  afterAll(() => app.close());

  test.each([
    ['known', '/', 200, '192.0.2.10'],
    ['unknown', '/unknown', 404, '192.0.2.11'],
  ])('should limit rate on %s routes', async (_, url, statusCode, remoteAddress) => {
    const statusCodes = [];
    for (let i = 0; i < 3; i += 1) {
      const response = await app.inject({ url, remoteAddress });
      statusCodes.push(response.statusCode);
    }
    expect(statusCodes).toEqual([statusCode, statusCode, 429]);
  });
});
