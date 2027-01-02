import pino from 'pino';
import packageJson from '../../../package.json' with { type: 'json' };

describe('logger', () => {
  const { argv } = process;

  afterEach(() => {
    process.argv = argv;
  });

  test('prints pretty logs in the dev script', async () => {
    const [, flags] = packageJson.scripts.dev.replaceAll("'", '').split('index.js ');
    process.argv = ['node', 'index.js', ...flags.split(' ')];
    const transportSpy = vi.spyOn(pino, 'transport');
    await import('./logger.js');
    expect(transportSpy).toHaveBeenCalledWith({ target: 'pino-pretty' });
  });
});
