import { STATUS_CODES } from 'node:http';
import type { FastifyError, FastifyReply, FastifyRequest } from 'fastify';

const handleError = (err: FastifyError, request: FastifyRequest, reply: FastifyReply): void => {
  const statusCode = err.statusCode ?? 500;
  request.log[statusCode < 500 ? 'warn' : 'error']({ err }, 'handleError');
  reply.status(statusCode).send({ error: STATUS_CODES[statusCode] });
};

export default handleError;
