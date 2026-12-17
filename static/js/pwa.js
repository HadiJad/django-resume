/* Progressive Web App: register the root-scoped service worker. */
(function () {
  'use strict';

  if (!('serviceWorker' in navigator)) {
    return;
  }

  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {
      /* The site keeps working normally without service worker support. */
    });
  });
})();
