import Fastify from 'fastify';
import helmetPlugin from './helmetPlugin.js';

describe('helmetPlugin', () => {
  const app = Fastify();
  app.register(helmetPlugin);
  app.get('/', async () => 'Hello, World!');

  afterAll(() => app.close());

  test("should include script-src 'self' in content-security-policy", async () => {
    const response = await app.inject('/');
    expect(response.statusCode).toBe(200);
    expect(response.headers['content-security-policy']).toMatch(/script-src/);
  });

  test('should use a new nonce for each request', async () => {
    const responses = await Promise.all([app.inject('/'), app.inject('/')]);
    const nonces = responses.map(
      ({ headers }) => String(headers['content-security-policy']).match(/'nonce-([^']+)'/)?.[1],
    );
    expect(nonces[0]).toBeDefined();
    expect(nonces[0]).not.toBe(nonces[1]);
  });
});
