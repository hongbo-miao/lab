import type { FastifyPluginAsync } from 'fastify';
import processRequest from 'graphql-upload/processRequest.mjs';
import handleGraphQL from '../controllers/handleGraphQL.js';
import handleGraphQLWebSocket from '../controllers/handleGraphQLWebSocket.js';

const graphQLRoutes: FastifyPluginAsync = async (app) => {
  app.addContentTypeParser('multipart/form-data', (request, payload, done) => done(null));

  app.addHook('preValidation', async (request, reply) => {
    if (request.mediaType === 'multipart/form-data') {
      request.body = await processRequest(request.raw, reply.raw, {
        maxFileSize: 1e6, // 1MB
        maxFiles: 1,
      });
      // graphql-http only accepts JSON
      request.headers = { 'content-type': 'application/json; charset=utf-8' };
    }
  });

  app.route({ method: 'GET', url: '/graphql', handler: handleGraphQL, wsHandler: handleGraphQLWebSocket });
  app.post('/graphql', handleGraphQL);
};

export default graphQLRoutes;
