import packageJson from '../package.json' with { type: 'json' };

describe('config', () => {
  const { argv } = process;

  afterEach(() => {
    process.argv = argv;
  });

  test('hides HTTP logs in the dev script', async () => {
    const [, flags] = packageJson.scripts.dev.replaceAll("'", '').split('index.js ');
    process.argv = ['node', 'index.js', ...flags.split(' ')];
    const { default: config } = await import('./config.js');
    expect(config.shouldHideHttpLog).toBe(true);
  });
});
