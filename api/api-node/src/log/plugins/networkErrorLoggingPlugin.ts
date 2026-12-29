import fastifyPlugin from 'fastify-plugin';

const NEL = JSON.stringify({
  report_to: 'default',
  max_age: 31536000,
  include_subdomains: true,
});

const networkErrorLoggingPlugin = fastifyPlugin(async (app) => {
  app.addHook('onRequest', async (request, reply) => {
    reply.header('NEL', NEL);
  });
});

export default networkErrorLoggingPlugin;
