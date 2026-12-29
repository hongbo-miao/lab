import type { Attributes } from '@opentelemetry/api';
import type { FastifyReply, FastifyRequest } from 'fastify';
import meter from '../../reliability/utils/meter.js';

const cspViolationCounter = meter.createCounter('cspViolationCounter', {
  description: 'Count CSP violations',
});

const reportCSPViolation = async (
  request: FastifyRequest<{ Body: { 'csp-report'?: Attributes } }>,
  reply: FastifyReply,
): Promise<void> => {
  request.log.warn(request.body, 'reportCSPViolation');
  cspViolationCounter.add(1, request.body['csp-report']);
  return reply.send('OK');
};

export default reportCSPViolation;
