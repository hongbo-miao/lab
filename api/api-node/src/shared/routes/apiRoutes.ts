import multipart from '@fastify/multipart';
import type { FastifyPluginAsync } from 'fastify';
import authHook from '../../security/hooks/authHook.js';
import violationRoutes from '../../security/routes/violationRoutes.js';
import uploadFile from '../../storage/controllers/uploadFile.js';

const apiRoutes: FastifyPluginAsync = async (app) => {
  app.register(violationRoutes, { prefix: '/violation' });

  app.register(multipart, {
    limits: { fileSize: 1e6 }, // 1MB
  });
  app.post('/upload-file', { onRequest: authHook }, uploadFile);
};

export default apiRoutes;
