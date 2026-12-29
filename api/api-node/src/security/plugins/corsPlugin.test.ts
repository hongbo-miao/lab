import Fastify from 'fastify';
import corsPlugin from './corsPlugin.js';

describe('corsPlugin', () => {
  const allowOrigins = ['https://www.hongbomiao.com'];

  const app = Fastify();
  app.register(corsPlugin, { allowOrigins });
  app.get('/', async () => 'Hello, World!');

  afterAll(() => app.close());

  test('should succeed if origin is undefined for server-to-server requests and REST tools)', async () => {
    const response = await app.inject('/');
    expect(response.statusCode).toBe(200);
  });

  test('should succeed if origin is in whitelist', async () => {
    const [origin] = allowOrigins;
    const response = await app.inject({ url: '/', headers: { origin } });
    expect(response.statusCode).toBe(200);
    expect(response.headers['access-control-allow-origin']).toBe(origin);
  });

  test('should fail if origin is not in whitelist', async () => {
    const response = await app.inject({ url: '/', headers: { origin: 'https://evil.com' } });
    expect(response.statusCode).toBe(500);
    expect(response.headers['access-control-allow-origin']).toBeUndefined();
  });
});
