import { posthog } from 'posthog-js';
import config from '@/config';

const initPostHog = (): void => {
  const { projectToken, config: postHogConfig } = config.postHogOptions;
  posthog.init(projectToken, postHogConfig);
};

export default initPostHog;
