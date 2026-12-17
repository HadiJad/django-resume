/* django-resume service worker: offline app shell and static asset cache. */
'use strict';

const CACHE_VERSION = 'django-resume-v2';
const OFFLINE_URL = '/offline/';

const PRECACHE_URLS = [
  OFFLINE_URL,
  '/manifest.webmanifest',
  '/static/css/tokens.css',
  '/static/css/main.css',
  '/static/css/hc-picker.css',
  '/static/css/dashboard.css',
  '/static/css/print.css',
  '/static/vendor/jalaali.js',
  '/static/js/i18n.js',
  '/static/js/theme.js',
  '/static/js/clock.js',
  '/static/js/hc-picker.js',
  '/static/js/table-filters.js',
  '/static/js/ui.js',
  '/static/js/session-idle.js',
  '/static/js/dashboard.js',
  '/static/js/pwa.js',
  '/static/fonts/Vazirmatn-Regular.woff2',
  '/static/fonts/Vazirmatn-Medium.woff2',
  '/static/fonts/Vazirmatn-SemiBold.woff2',
  '/static/fonts/Vazirmatn-Bold.woff2',
  '/static/fonts/inter-latin-400-normal.woff2',
  '/static/fonts/inter-latin-500-normal.woff2',
  '/static/fonts/inter-latin-600-normal.woff2',
  '/static/fonts/inter-latin-700-normal.woff2',
  '/static/img/favicon.svg',
  '/static/img/icon-192.png',
  '/static/img/icon-512.png',
  '/static/img/icon-maskable-512.png',
  '/static/img/apple-touch-icon.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE_VERSION).then(function (cache) {
      return Promise.allSettled(
        PRECACHE_URLS.map(function (url) {
          return cache.add(new Request(url, { cache: 'reload' }));
        })
      );
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys.filter(function (key) {
          return key !== CACHE_VERSION;
        }).map(function (key) {
          return caches.delete(key);
        })
      );
    }).then(function () {
      return self.clients.claim();
    })
  );
});

function offlineResponse() {
  return caches.match(OFFLINE_URL).then(function (cached) {
    if (cached) {
      return cached;
    }
    return new Response(
      '<!doctype html><html lang="en" dir="ltr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Offline</title><body style="font-family:sans-serif;padding:2rem;text-align:center"><h1>You are offline</h1><p>Reconnect to load this page.</p></body></html>',
      { headers: { 'Content-Type': 'text/html; charset=utf-8' } }
    );
  });
}

self.addEventListener('fetch', function (event) {
  const request = event.request;
  if (request.method !== 'GET') {
    return;
  }

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) {
    return;
  }

  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request).catch(function () {
        return offlineResponse();
      })
    );
    return;
  }

  if (url.pathname.indexOf('/static/') === 0) {
    event.respondWith(
      caches.match(request).then(function (cached) {
        const network = fetch(request).then(function (response) {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_VERSION).then(function (cache) {
              cache.put(request, copy);
            });
          }
          return response;
        }).catch(function () {
          return cached;
        });
        return cached || network;
      })
    );
  }
});
