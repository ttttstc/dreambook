export const PAGE_TITLES = Object.freeze({
  '/': 'Interactive Picture Books & Read-Aloud Stories | DreamBook',
  '/stories/': 'Interactive Stories for Kids | DreamBook Library',
  "/stories/otto-shy-moon/": "Otto and the Shy Moon · DreamBook",
  "/stories/nia-runaway-kite/": "Nia and the Runaway Kite · DreamBook",
  "/stories/fin-glowing-sea/": "Fin and the Glowing Sea · DreamBook",
  "/stories/pim-big-wish/": "Pim and the Big Wish · DreamBook",
  "/stories/mila-firebird/": "Mila and the Firebird Feather · DreamBook",
  "/stories/kiko-paper-crane/": "Kiko and the Paper Crane · DreamBook",
  "/stories/noy-rain-rocket/": "Noy and the Rain Rocket · DreamBook",
  "/stories/pong-water-festival/": "Pong and the Water Festival · DreamBook",
  "/stories/nadim-swordfish/": "Nadim and the Swordfish · DreamBook",
  "/stories/kaguya-moon-bamboo/": "Kaguya and the Moon Bamboo · DreamBook",
  "/stories/colette-paris-postcard/": "Colette and the Paris Postcard · DreamBook",
  "/stories/mei-year-beast/": "Mei and the Year Beast · DreamBook",
  "/stories/ruby-golden-gate/": "Ruby and the Golden Gate · DreamBook",
  "/stories/whit-london-bells/": "Whit and the London Bells · DreamBook",
  "/stories/lucia-tooth-mouse/": "Lucía and the Tooth Mouse · DreamBook",
  '/pricing': 'Yearly & Lifetime Membership Pricing | DreamBook',
  '/privacy': 'Privacy · DreamBook',
  '/terms': 'Terms · DreamBook',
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
