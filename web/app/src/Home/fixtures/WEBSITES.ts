import IconBrandGithub from '@tabler/icons-svelte-runes/icons/brand-github';
import IconBrandLinkedin from '@tabler/icons-svelte-runes/icons/brand-linkedin';
import IconBrandPinterest from '@tabler/icons-svelte-runes/icons/brand-pinterest';
import IconBrandX from '@tabler/icons-svelte-runes/icons/brand-x';
import type { Website } from '@/App/types/Website';

const WEBSITES: ReadonlyArray<Website> = [
  {
    name: 'Pinterest',
    icon: IconBrandPinterest,
    url: 'https://www.pinterest.com/hongbo_miao',
  },
  {
    name: 'GitHub',
    icon: IconBrandGithub,
    url: 'https://github.com/hongbo-miao',
  },
  {
    name: 'X',
    icon: IconBrandX,
    url: 'https://x.com/hongbo_miao',
  },
  {
    name: 'LinkedIn',
    icon: IconBrandLinkedin,
    url: 'https://www.linkedin.com/in/hongbomiao',
  },
];

export default WEBSITES;
