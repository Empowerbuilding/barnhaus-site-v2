/* Site & Plan Studio links — attribution passthrough (bh-studio-link, v1). Added 12/14.
   Loaded by every catalog page (plan pages, catalog index, project planner) that links to the Studio.

   The Studio is on its own subdomain and cannot read this site's storage, so its links carry the
   visitor's attribution in the URL. The Studio's own analytics (captureAttribution, in its
   /static/analytics.js) reads utm_*, gclid, fbclid and msclkid from the URL and sends them with
   each CRM lead submission (the account gate and "submit for review").

   The pages hold plain <a href="https://site.barnhaussteelbuilders.com/..."> links, which work
   without this script. It appends each attribution key, taking the first value found in:
     1. the current page URL,
     2. sessionStorage,
     3. localStorage,
   under both sets of key names this origin saves (same origin, one tab):
     React pages (src/utils/tracking.ts):            utm_source ... in sessionStorage, fbclid in localStorage
     catalog / plan pages (inline page script):      bh_utm_source ... in sessionStorage, bh_fbclid in localStorage
   Links are updated when the page loads and again at the moment of a click.
   The React pages use the equivalent helper getStudioUrl() in src/utils/studio.ts. */
(function () {
  'use strict';

  var STUDIO_ORIGIN = 'https://site.barnhaussteelbuilders.com';
  var STUDIO_HREF_PREFIX = STUDIO_ORIGIN + '/';
  var BASE_ATTR = 'data-studio-base';
  var KEYS = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gclid', 'fbclid', 'msclkid'];

  function read(store, key) {
    try {
      return window[store].getItem(key) || '';
    } catch (e) {
      return '';
    }
  }

  function currentParams() {
    return new URLSearchParams(window.location.search || '');
  }

  function valueFor(qp, key) {
    var v = qp.get(key) ||
      read('sessionStorage', key) || read('sessionStorage', 'bh_' + key) ||
      read('localStorage', key) || read('localStorage', 'bh_' + key) || '';
    return String(v).trim().slice(0, 200);
  }

  /* The link's own path, plan and source stay; attribution keys are added or refreshed. */
  function withAttribution(href) {
    try {
      var u = new URL(href, window.location.href);
      if (u.origin !== STUDIO_ORIGIN) return href;
      var qp = currentParams();
      for (var i = 0; i < KEYS.length; i++) {
        var v = valueFor(qp, KEYS[i]);
        if (v) u.searchParams.set(KEYS[i], v);
      }
      return u.toString();
    } catch (e) {
      return href;
    }
  }

  function refresh(a) {
    if (!a.hasAttribute(BASE_ATTR)) a.setAttribute(BASE_ATTR, a.getAttribute('href'));
    a.setAttribute('href', withAttribution(a.getAttribute(BASE_ATTR)));
  }

  function apply(scope) {
    var links = (scope || document).querySelectorAll('a[href^="' + STUDIO_HREF_PREFIX + '"]');
    for (var i = 0; i < links.length; i++) refresh(links[i]);
  }

  function init() {
    // Google Ads click id: saved the way the page script saves fbclid and the UTMs,
    // so a click on any later page still carries it.
    try {
      var gclid = currentParams().get('gclid');
      if (gclid) window.sessionStorage.setItem('gclid', String(gclid).slice(0, 200));
    } catch (e) {}
    apply(document);
  }

  // Capture phase, so the href is refreshed before the browser reads it for the navigation.
  document.addEventListener('click', function (e) {
    var el = e.target;
    var a = el && el.closest ? el.closest('a[' + BASE_ATTR + ']') : null;
    if (a) refresh(a);
  }, true);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
