import valkey from '../../security/utils/valkey.js';

const checkValkeyHealth = async (): Promise<boolean> => {
  const pong = await valkey.ping();
  return pong === 'PONG';
};

export default checkValkeyHealth;
