import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { unified } from '@astrojs/markdown-remark';
import { courseGroups, remarkTutorialLinks } from './scripts/tutorial-links.mjs';

export default defineConfig({
  site: 'https://notes.psiqaq.cn',
  base: '/QCBlender',
  trailingSlash: 'always',
  output: 'static',
  cacheDir: './.astro/cache/',
  markdown: { processor: unified({ remarkPlugins: [remarkTutorialLinks], smartypants: false }) },
  integrations: [starlight({
    title: 'QCBlender',
    description: '在 Blender 中探索量子化学结果。',
    defaultLocale: 'root',
    locales: { root: { label: '简体中文', lang: 'zh-CN' } },
    components: {
      SiteTitle: './src/components/DocsSiteTitle.astro',
      Footer: './src/components/DocsFooter.astro',
    },
    customCss: ['./src/styles/docs.css'],
    social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/psiQAQ/QCBlender' }],
    sidebar: [
      { label: '教程导航', slug: 'docs' },
      ...courseGroups.map(({ label, pages }) => ({
        label,
        items: pages.map(({ slug, title }) => ({ label: title, slug })),
      })),
      { label: '旧版图文教程', collapsed: true, items: [
        { label: '安装与第一张轨道图', slug: 'docs/getting-started' },
        { autogenerate: { directory: 'docs/topics' } },
      ] },
      { label: '操作入口索引', slug: 'docs/reference' },
      { label: '文件格式与科学数据', link: '/formats/' },
      { label: '版本与安装材料', link: '/downloads/' },
    ],
  })],
});
