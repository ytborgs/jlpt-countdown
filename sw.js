const CACHE_PREFIX = 'jlpt-n3-';
const CACHE = 'jlpt-n3-v115-auto-next-countdown';
const RELEASE = '86';
const ASSETS = [
  `./settings.css?v=${RELEASE}-copyright-1`,
  `./study-data/katakana-n3-121.json?v=${RELEASE}`, './exam-quiz-summary.html', `./exam-quiz-summary.js?v=${RELEASE}-summary-quiz-7`,
  `./exam-quiz-summary-render.js?v=${RELEASE}-summary-quiz-7`, `./exam-quiz-summary.css?v=${RELEASE}-summary-quiz-7`,
  `./exam-quiz-summary-catalog.css?v=${RELEASE}-summary-quiz-7`, `./study-data/quiz-summary-catalog.json?v=${RELEASE}-summary-quiz-7`,
  `./exam-summary-view.css?v=${RELEASE}-summary-4`, `./exam-summary-view.js?v=${RELEASE}-summary-4`,
  `./exam-order-core.js?v=${RELEASE}`, `./exam-order.js?v=${RELEASE}`, `./exam-review-header.css?v=${RELEASE}-compact-1`, `./exam-review-header.js?v=${RELEASE}-compact-1`,
  './', './index.html', './manifest.webmanifest', './icon.svg', './apple-touch-icon.png',
  './grammar.html', './grammar.js', `./grammar.js?v=${RELEASE}`, './grammar.css', './grammar.json',
  './settings.html', './exam-prep.html', './profile.html', './exam-kanji-day-1.html', './exam-kanji-day-1-list.html', './exam-kanji-day-1-list.css', './exam-kanji-day-1-list.js', `./exam-kanji-day-1-list.css?v=${RELEASE}`, `./exam-kanji-day-1-list.js?v=${RELEASE}`, './exam-vocab-day-2.html', `./exam-vocab-day-2.css?v=${RELEASE}-plain-2`, './exam-vocab-day-2.js', './exam-vocab-day-2-quiz.html', './exam-final-review.html', './exam-final-review.css', './exam-final-review.js', `./exam-final-review.css?v=${RELEASE}-tips-9`, `./exam-final-review.js?v=${RELEASE}-sections-3`, './exam-final-review-sync.js', `./exam-final-review-sync.js?v=${RELEASE}`, './exam-prep-list-stats.css', './exam-prep-list-stats.js', `./exam-prep-list-stats.css?v=${RELEASE}`, `./exam-prep-list-stats.js?v=${RELEASE}`, './exam-synonym-day-3.html', `./exam-synonym-day-3.css?v=${RELEASE}-plain-2`, './exam-synonym-day-3.js', './exam-usage-day-3.html', './exam-synonym-day-3-quiz.html', `./settings.css?v=${RELEASE}`, './settings.js',
  './study.html', `./study.css?v=${RELEASE}`, `./study.js?v=${RELEASE}`,
  `./study-storage.js?v=${RELEASE}`, `./study-session.js?v=${RELEASE}`,
  `./study-render.js?v=${RELEASE}`, `./study-flash.js?v=${RELEASE}`,
  './release.js', './register-sw.js',
  `./theme.js?v=${RELEASE}`, `./theme.css?v=${RELEASE}`,
  `./study-data/topics.json?v=${RELEASE}`,
  `./study-data/collections.json?v=${RELEASE}`, `./study-data/grammar.json?v=${RELEASE}`, `./study-data/kanji.json?v=${RELEASE}`,
  `./study-data/verbs.json?v=${RELEASE}`, `./study-data/kanji-quiz.json?v=${RELEASE}`, `./study-data/synonyms.json?v=${RELEASE}`,
  `./study-data/usage-quiz.json?v=${RELEASE}`, `./study-data/hard-quiz.json?v=${RELEASE}`, `./study-data/near-synonyms.json?v=${RELEASE}`,
  `./study-data/star-rearrange.json?v=${RELEASE}`, `./study-data/kanji-day-1-quiz.json?v=${RELEASE}`, `./study-data/kanji-day-1-list.json?v=${RELEASE}`, `./study-data/vocab-day-2.json?v=${RELEASE}`, `./study-data/vocab-day-2-quiz.json?v=${RELEASE}`, `./study-data/synonym-day-3.json?v=${RELEASE}`, `./study-data/usage-day-3-quiz.json?v=${RELEASE}`, `./study-data/synonym-day-3-quiz.json?v=${RELEASE}`, `./study-data/final-review-quiz.json?v=${RELEASE}`, `./study-data/grammar-day-4.json?v=${RELEASE}`,   `./study-data/grammar-day-4-quiz.json?v=${RELEASE}`, `./study-data/exam-stats-day-1-3.json?v=${RELEASE}`, `./study-data/exam-sources.json?v=${RELEASE}`, `./study-data/exam-sources.json?v=${RELEASE}-summary-quiz-7`,
  `./study-data/adverbs.json?v=${RELEASE}`, `./study-data/adverb-patterns.json?v=${RELEASE}`, `./study-data/bi-kip-answers.json?v=${RELEASE}`,
  `./study-data/bi-kip.json?v=${RELEASE}`, `./study-data/connectors.json?v=${RELEASE}`, `./study-data/exam-tips.json?v=${RELEASE}`,
  `./study-data/grammar-set.json?v=${RELEASE}`, `./study-data/jido-tado.json?v=${RELEASE}`, `./study-data/ebook-grammar.json?v=${RELEASE}`,
  `./study-data/so-tay-idioms.json?v=${RELEASE}`,
  './mock.html', './mock-listening.html', `./mock.css?v=${RELEASE}`, `./mock.js?v=${RELEASE}`, `./mock-core.js?v=${RELEASE}`, `./mock-render.js?v=${RELEASE}`, `./mock-listening.js?v=${RELEASE}`,
  `./study-data/mock/mock-n3-01.json?v=${RELEASE}`, `./study-data/mock/mini-mock-n3-01.json?v=${RELEASE}`,
  './grammar-75.html', `./grammar-75.css?v=${RELEASE}`, `./grammar-75.js?v=${RELEASE}`, `./study-data/grammar-75-crosscheck.json?v=${RELEASE}`,
  `./study-data/mock/mock-n3-01-listening.json?v=${RELEASE}`, `./study-data/mock/mini-mock-n3-01-listening.json?v=${RELEASE}`,
];

const isNavRequest = request =>
  request.mode === 'navigate' ||
  (request.method === 'GET' && request.headers.get('accept')?.includes('text/html'));

const isScriptOrData = url =>
  /\.(?:js|mjs|css|json|webmanifest)(?:$|\?)/i.test(url.pathname + url.search) ||
  url.pathname.includes('/study-data/');

const htmlFallback = url => {
  const path = url.pathname.replace(/\/$/, '/') || '/';
  if (path.endsWith('/study.html') || path.endsWith('/study')) return './study.html';
  if (path.endsWith('/settings.html')) return './settings.html';
  if (path.endsWith('/grammar.html')) return './grammar.html';
  if (path.endsWith('/profile.html')) return './profile.html';
  if (path.endsWith('/exam-kanji-day-1.html')) return './exam-kanji-day-1.html';
  if (path.endsWith('/exam-kanji-day-1-list.html')) return './exam-kanji-day-1-list.html';
  if (path.endsWith('/exam-vocab-day-2.html')) return './exam-vocab-day-2.html';
  if (path.endsWith('/exam-vocab-day-2-quiz.html')) return './exam-vocab-day-2-quiz.html';
  if (path.endsWith('/exam-synonym-day-3.html')) return './exam-synonym-day-3.html';
  if (path.endsWith('/exam-synonym-day-3-quiz.html')) return './exam-synonym-day-3-quiz.html';
  if (path.endsWith('/exam-usage-day-3.html')) return './exam-usage-day-3.html';
  if (path.endsWith('/exam-quiz-summary.html')) return './exam-quiz-summary.html';
  if (path.endsWith('/grammar-75.html')) return './grammar-75.html';
  if (path.endsWith('/mock.html')) return './mock.html';
  if (path.endsWith('/mock-listening.html')) return './mock-listening.html';
  return './index.html';
};

self.addEventListener('install', event => {
  // Precache the new release but stay in waiting until the client asks to activate.
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)));
});

self.addEventListener('message', event => {
  if (event.data && event.data.type === 'SKIP_WAITING') self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys
        .filter(key => key.startsWith(CACHE_PREFIX) && key !== CACHE)
        .map(key => caches.delete(key)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  // Audio is streamed with Range requests; Safari iOS breaks if a worker answers them with a cached 200.
  if (event.request.headers.has('range') || /\.(?:m4a|mp3|aac|wav)$/i.test(url.pathname)) return;

  event.respondWith((async () => {
    try {
      // Revalidate HTML so a normal reload cannot reuse an old HTTP-cached page.
      const response = await fetch(event.request, isNavRequest(event.request) ? { cache: 'no-cache' } : undefined);
      // Never treat error/HTML error pages as successful module/data responses.
      if (response.ok) {
        const copy = response.clone();
        event.waitUntil(caches.open(CACHE).then(cache => cache.put(event.request, copy)));
      }
      return response;
    } catch {
      const cached = await caches.match(event.request);
      if (cached) return cached;
      // HTML fallback only for navigations — never for JS/JSON/CSS.
      if (isNavRequest(event.request) && !isScriptOrData(url)) {
        const fallback = await caches.match(htmlFallback(url));
        if (fallback) return fallback;
      }
      return new Response('Offline', { status: 503, statusText: 'Offline' });
    }
  })());
});

