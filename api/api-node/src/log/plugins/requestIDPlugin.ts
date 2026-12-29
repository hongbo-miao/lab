import fastifyPlugin from 'fastify-plugin';

const requestIDPlugin = fastifyPlugin(async (app) => {
  app.addHook('onRequest', async (request, reply) => {
    reply.header('X-Request-Id', request.id);
  });
});

export default requestIDPlugin;
