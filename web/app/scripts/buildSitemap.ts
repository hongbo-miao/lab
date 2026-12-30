import { promises as fsp } from 'fs';
import { EnumChangefreq, type SitemapItemLoose, type SitemapStreamOptions } from 'sitemap';
import generateSitemap from './generateSitemap.js';

const buildSitemap = async (): Promise<void> => {
  const options: SitemapStreamOptions = {
    hostname: 'https://www.hongbomiao.com',
  };
  const links: ReadonlyArray<SitemapItemLoose> = [{ url: '/', changefreq: EnumChangefreq.HOURLY, priority: 1 }];
  const sitemap = await generateSitemap(options, links);
  await fsp.writeFile('public/sitemap.xml', sitemap);
};

export default buildSitemap;
