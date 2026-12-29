import { STATUS_CODES } from 'node:http';
import type { FastifyError, FastifyReply, FastifyRequest } from 'fastify';

const handleError = (err: FastifyError, request: FastifyRequest, reply: FastifyReply): void => {
  request.log.error({ err }, 'handleError');

  const statusCode = err.statusCode ?? 500;
  reply.status(statusCode).send({ error: STATUS_CODES[statusCode] });
};

export default handleError;
