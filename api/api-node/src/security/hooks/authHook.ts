import type { onRequestAsyncHookHandler } from 'fastify';
import verifyJWTTokenAndExtractMyID from '../utils/verifyJWTTokenAndExtractMyID.js';

const authHook: onRequestAsyncHookHandler = async (request, reply) => {
  const { authorization } = request.headers;
  if (authorization == null) {
    return reply.status(403).send({ error: 'Forbidden' });
  }

  try {
    verifyJWTTokenAndExtractMyID(authorization);
  } catch (err) {
    request.log.warn({ err }, 'authHook');
    return reply.status(401).send({ error: 'Unauthorized' });
  }
};

export default authHook;
