import fastifyPlugin from 'fastify-plugin';

const responseTimePlugin = fastifyPlugin(async (app) => {
  app.addHook('onSend', async (request, reply) => {
    reply.header('X-Response-Time', `${reply.elapsedTime.toFixed(3)}ms`);
  });
});

export default responseTimePlugin;
