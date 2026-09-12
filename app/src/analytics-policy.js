export const PAGE_TITLES = Object.freeze({
  '/': 'Interactive Picture Books & Read-Aloud Stories | StoryComet',
  '/stories/': 'Interactive Stories for Kids | StoryComet Library',
  "/stories/otto-shy-moon/": "Otto and the Shy Moon · StoryComet",
  "/stories/nia-runaway-kite/": "Nia and the Runaway Kite · StoryComet",
  "/stories/fin-glowing-sea/": "Fin and the Glowing Sea · StoryComet",
  "/stories/pim-big-wish/": "Pim and the Big Wish · StoryComet",
  "/stories/mila-firebird/": "Mila and the Firebird Feather · StoryComet",
  "/stories/kiko-paper-crane/": "Kiko and the Paper Crane · StoryComet",
  "/stories/noy-rain-rocket/": "Noy and the Rain Rocket · StoryComet",
  "/stories/pong-water-festival/": "Pong and the Water Festival · StoryComet",
  "/stories/nadim-swordfish/": "Nadim and the Swordfish · StoryComet",
  "/stories/kaguya-moon-bamboo/": "Kaguya and the Moon Bamboo · StoryComet",
  "/stories/colette-paris-postcard/": "Colette and the Paris Postcard · StoryComet",
  "/stories/mei-year-beast/": "Mei and the Year Beast · StoryComet",
  "/stories/ruby-golden-gate/": "Ruby and the Golden Gate · StoryComet",
  "/stories/whit-london-bells/": "Whit and the London Bells · StoryComet",
  "/stories/lucia-tooth-mouse/": "Lucía and the Tooth Mouse · StoryComet",
  '/pricing': 'Yearly & Lifetime Membership Pricing | StoryComet',
  '/privacy': 'Privacy · StoryComet',
  '/terms': 'Terms · StoryComet',
});

export function analyticsPage(href) {
  const url = new URL(href);
  if (url.origin !== 'https://storycomet.app') return null;
  const pathname = ['/pricing.html', '/privacy.html', '/terms.html'].includes(url.pathname) ? url.pathname.slice(0,-5) : url.pathname;
  if (!Object.hasOwn(PAGE_TITLES, pathname)) return null;
  // Auth and checkout links can contain private values, even outside their usual routes.
  if ([...url.searchParams.keys()].some(key => /token|code|email|session|password|error/i.test(key))) return null;
  if (url.hash && url.hash !== '#analytics') return null;
  return {page_location: `https://storycomet.app${pathname}`, page_title: PAGE_TITLES[pathname], page_referrer: ''};
}
