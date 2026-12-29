import websocket from '@fastify/websocket';
import Fastify from 'fastify';
import jsonwebtoken from 'jsonwebtoken';
import config from '../../config.js';

// graphql-depth-limit is CommonJS, so Jest needs graphql loaded before it
await import('graphql');
const { default: graphQLRoutes } = await import('./graphQLRoutes.js');

const upload = async (size: number, headers: Record<string, string> = {}) => {
  const form = new FormData();
  form.append(
    'operations',
    JSON.stringify({
      query: 'mutation ($file: Upload!) { uploadFile(file: $file) { name } }',
      variables: { file: null },
    }),
  );
  form.append('map', JSON.stringify({ 0: ['variables.file'] }));
  form.append('0', new Blob(['a'.repeat(size)]), 'a.txt');

  const request = new Request('http://localhost', { method: 'POST', body: form });
  return {
    method: 'POST',
    url: '/graphql',
    headers: { ...headers, 'content-type': request.headers.get('content-type') ?? '' },
    payload: Buffer.from(await request.arrayBuffer()),
  } as const;
};

describe('graphQLRoutes', () => {
  const token = jsonwebtoken.sign({ id: '1', email: 'me@me.com' }, config.jwtSecret);
  const authorization = `Bearer ${token}`;

  const app = Fastify();
  app.register(websocket);
  app.register(graphQLRoutes);

  afterAll(() => app.close());

  test('should accept WebSocket connections', async () => {
    await app.ready();
    const socket = await app.injectWS('/graphql', { headers: { 'sec-websocket-protocol': 'graphql-transport-ws' } });
    expect(socket.readyState).toBe(socket.OPEN);
    socket.terminate();
  });

  test('should upload a file', async () => {
    const response = await app.inject(await upload(10, { authorization }));
    expect(response.json()).toEqual({ data: { uploadFile: { name: 'a.txt' } } });
  });

  test('should reject a file over the size limit', async () => {
    const response = await app.inject(await upload(1.5e6, { authorization }));
    expect(response.json().data.uploadFile).toBeNull();
    expect(response.json().errors[0].message).toMatch(/exceeds/);
  });

  test('should reject an upload without a token', async () => {
    const response = await app.inject(await upload(10));
    expect(response.json().errors[0].message).toBe('Not Authorised!');
  });
});
