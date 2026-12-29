import fastifyPlugin from 'fastify-plugin';
import config from '../../config.js';
import isProduction from '../../shared/utils/isProduction.js';

const REPORT_TO = JSON.stringify({
  group: 'default',
  max_age: 31536000,
  include_subdomains: true,
  endpoints: [
    {
      url: isProduction() ? config.reportUri.reportToUrl : '/api/violation/report-to',
      priority: 1,
    },
  ],
});

const reportToPlugin = fastifyPlugin(async (app) => {
  app.addHook('onRequest', async (request, reply) => {
    reply.header('Report-To', REPORT_TO);
  });
});

export default reportToPlugin;
