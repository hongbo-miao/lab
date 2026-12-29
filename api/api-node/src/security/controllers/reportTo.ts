import type { FastifyReply, FastifyRequest } from 'fastify';

const reportTo = async (request: FastifyRequest, reply: FastifyReply): Promise<void> => {
  request.log.warn(request.body, 'reportTo');
  return reply.send('OK');
};

export default reportTo;
