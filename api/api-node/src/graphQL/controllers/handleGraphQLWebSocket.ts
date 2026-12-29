import { execute, subscribe } from 'graphql';
import { makeHandler } from 'graphql-ws/use/@fastify/websocket';
import applyPermissions from '../permissions/permissions.js';
import subscriptionSchema from '../schemas/subscriptionSchema.js';

const handleGraphQLWebSocket = makeHandler({
  schema: applyPermissions(subscriptionSchema),
  execute,
  subscribe,
});

export default handleGraphQLWebSocket;
