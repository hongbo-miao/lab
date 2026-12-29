import rateLimit from '@fastify/rate-limit';
import fastifyPlugin from 'fastify-plugin';
import type Redis from 'ioredis';

type Options = {
  redis: Redis;
  max?: number;
  timeWindow?: number;
};

const MAX = 300; // Number of requests
const TIME_WINDOW = 60e3; // Per 60 seconds

const rateLimitPlugin = fastifyPlugin<Options>(async (app, { redis, max = MAX, timeWindow = TIME_WINDOW }) => {
  await app.register(rateLimit, {
    redis,
    max,
    timeWindow,
    skipOnError: true, // Keep serving when Redis is down
  });

  // Unknown routes are not limited by default
  app.setNotFoundHandler({ preHandler: app.rateLimit() }, (request, reply) => {
    reply.status(404).send({ error: 'Not Found' });
  });
});

export default rateLimitPlugin;
