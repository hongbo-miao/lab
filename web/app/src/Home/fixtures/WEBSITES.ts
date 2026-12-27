import { TbBrandGithub, TbBrandLinkedin, TbBrandPinterest, TbBrandX } from 'react-icons/tb';
import type { Website } from '@/App/types/Website';

const WEBSITES: ReadonlyArray<Website> = [
  {
    name: 'Pinterest',
    icon: TbBrandPinterest,
    url: 'https://www.pinterest.com/hongbo_miao',
  },
  {
    name: 'GitHub',
    icon: TbBrandGithub,
    url: 'https://github.com/hongbo-miao',
  },
  {
    name: 'X',
    icon: TbBrandX,
    url: 'https://x.com/hongbo_miao',
  },
  {
    name: 'LinkedIn',
    icon: TbBrandLinkedin,
    url: 'https://www.linkedin.com/in/hongbomiao',
  },
];

export default WEBSITES;
