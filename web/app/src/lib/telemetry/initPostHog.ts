import config from '$lib/config';
import { posthog } from 'posthog-js';

const initPostHog = (): void => {
  const { projectToken, config: postHogConfig } = config.postHogOptions;
  posthog.init(projectToken, postHogConfig);
};

export default initPostHog;
