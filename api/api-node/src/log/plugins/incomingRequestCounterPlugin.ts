import fastifyPlugin from 'fastify-plugin';
import meter from '../../reliability/utils/meter.js';

const incomingRequestCounterPlugin = fastifyPlugin(async (app) => {
  const incomingRequestCounter = meter.createCounter('incomingRequestCounter', {
    description: 'Count incoming requests',
  });

  app.addHook('onRequest', async (request) => {
    const [path] = request.url.split('?');
    incomingRequestCounter.add(1, { path });
  });
});

export default incomingRequestCounterPlugin;
