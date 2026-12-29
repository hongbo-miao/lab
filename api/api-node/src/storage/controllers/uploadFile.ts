import type { FastifyReply, FastifyRequest } from 'fastify';

const uploadFile = async (request: FastifyRequest, reply: FastifyReply): Promise<void> => {
  const file = await request.file();
  if (file?.fieldname !== 'file') {
    return reply.status(400).send({ error: 'Bad Request' });
  }

  const { fieldname, filename, encoding, mimetype } = file;
  const { length: size } = await file.toBuffer();
  request.log.info({ fieldname, filename, encoding, mimetype, size }, 'uploadFile');
  return reply.send('OK');
};

export default uploadFile;
