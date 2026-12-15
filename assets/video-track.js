/* video-track.js — video sessions on the Barnhaus website (bh-video-track, v2). Added 12/15.
   Loaded by every catalog page (plan pages, catalog index) and by the React pages.

   Each playback of a video on a page is one session. The script reports it to the CRM
   (POST https://crm.empowerbuilding.ai/api/activities/video, table video_sessions): when it started,
   how often it was played, how many seconds were watched, how far the visitor got (0-100 %), whether
   it ran to the end, and whether the visitor left while it was open. The report is sent at the start,
   at each quarter of the video, at the end, every 20 seconds while it plays, and when the page is
   hidden. Each report carries the running totals, so the newest one is the truth.

   Two kinds of video:
     - a video file in a <video> element (the plan videos on 48 plan pages, the steel-frame tour, the
       home page tour): read from the element;
     - a YouTube walkthrough in an iframe (5 plan pages): the page embeds it with enablejsapi=1, so the
       script asks the player for its state and position once a second and listens to its answers.

   No personal data is sent: the visitor id is the same random id the page-view tracking uses, plus the
   page path, the video, the campaign values of the visit and whether the device is a phone.
   The script never interferes with the players: every part is wrapped so that a failure is silent. */
(function () {
  'use strict';

  var ENDPOINT = 'https://crm.empowerbuilding.ai/api/activities/video';
  var QUARTILES = [25, 50, 75, 100];
  var PROGRESS_EVERY_MS = 20000;
  var YT_ORIGIN = /^https:\/\/(www\.)?youtube(-nocookie)?\.com$/;
  var trackers = [];

  // ---------------------------------------------------------------- page facts
  /* 'test' marks visits opened with ?bh_video_test=1 (checks of the tracking itself); the daily report leaves them out. */
  function site() {
    if (/(^|[?&])bh_video_test=1/.test(location.search || '')) return 'test';
    return /^dev\./.test(location.hostname || '') ? 'dev' : 'barnhaus';
  }

  function visitorId() {
    try {
      if (window.CRMTracking && typeof window.CRMTracking.getVisitorId === 'function') {
        var id = window.CRMTracking.getVisitorId();
        if (id) return id;
      }
    } catch (e) {}
    try { return localStorage.getItem('_crm_visitor_id') || null; } catch (e) { return null; }
  }

  function campaign(name) {
    try {
      var v = new URLSearchParams(location.search || '').get(name);
      if (v) return v.slice(0, 200);
      v = sessionStorage.getItem(name) || sessionStorage.getItem('bh_' + name) || '';
      return v ? v.slice(0, 200) : null;
    } catch (e) { return null; }
  }

  function planSlug() {
    var m = (location.pathname || '').match(/^\/plans\/([a-z0-9_-]+)\/?$/i);
    return m && m[1].toLowerCase() !== 'project-planner' ? m[1].toLowerCase() : null;
  }

  function referrerHost() {
    try { return document.referrer ? new URL(document.referrer).hostname.slice(0, 200) : null; } catch (e) { return null; }
  }

  function device() {
    try {
      return ((window.matchMedia && matchMedia('(pointer: coarse)').matches) || window.innerWidth < 768) ? 'mobile' : 'desktop';
    } catch (e) { return null; }
  }

  function srcOf(v) {
    try {
      var s = v.currentSrc || v.src || '';
      if (!s) { var source = v.querySelector('source'); s = source ? source.src : ''; }
      return String(s || '');
    } catch (e) { return ''; }
  }

  /* Where the video sits on the page: the plan's own video, the steel-frame tour, a gallery video. */
  function labelFor(v, videos) {
    var src = srcOf(v);
    if (v.closest('#sf-vidbox') || /structural-tour/.test(src)) return 'steel-tour';
    if (v.closest('.player')) return 'hero';
    var gallery = v.closest('.gallery');
    if (gallery || v.closest('.badge-video')) {
      var siblings = gallery ? [].slice.call(gallery.querySelectorAll('video')) : videos;
      return 'gallery-' + (siblings.indexOf(v) + 1);
    }
    return 'video-' + (videos.indexOf(v) + 1);
  }

  // ---------------------------------------------------------------- sessions
  function newSession(id, src, autoplay) {
    var s = { id: id, src: (src || '').slice(0, 300), autoplay: !!autoplay, startedAt: 0, plays: 0, watch: 0, maxPercent: 0, duration: null,
      completed: false, quarters: {}, sent: {}, reason: 'start', lastProgressAt: 0, timer: null };
    trackers.push(s);
    return s;
  }

  function record(s, muted) {
    return {
      // The visitor id is read once per session, so every report of a session keeps the same key.
      anonymous_id: s.visitor === undefined ? (s.visitor = visitorId()) : s.visitor,
      site: site(),
      page_path: (location.pathname || '/').slice(0, 300),
      page_title: (document.title || '').slice(0, 200),
      plan_slug: planSlug(),
      video_id: s.id,
      video_src: s.src,
      autoplay: s.autoplay,
      started_at: new Date(s.startedAt).toISOString(),
      plays: s.plays,
      watch_seconds: Math.round(s.watch * 10) / 10,
      duration_seconds: s.duration == null ? null : Math.round(s.duration * 10) / 10,
      max_percent: Math.round(s.maxPercent * 10) / 10,
      completed: s.completed,
      ended_reason: s.reason,
      muted: typeof muted === 'boolean' ? muted : null,
      device: device(),
      utm_source: campaign('utm_source'),
      utm_medium: campaign('utm_medium'),
      utm_campaign: campaign('utm_campaign'),
      referrer_host: referrerHost()
    };
  }

  /* Sent with fetch and keepalive, so a report still goes out while the page is closing.
     sendBeacon is not used on purpose: it always sends cookies, and the CRM then has to answer with
     the site's own address instead of "*", which it does not do. */
  function post(payload) {
    try {
      fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), keepalive: true, credentials: 'omit' }).catch(function () {});
    } catch (e) {}
  }

  /* One report per reason, unless forced (the running totals have grown since). */
  function send(s, muted, reason, force) {
    if (!s.startedAt) return;
    if (s.sent[reason] && !force) return;
    s.sent[reason] = true;
    s.reason = reason;
    post(record(s, muted));
  }

  function started(s) {
    if (!s.startedAt) s.startedAt = Date.now();
    s.plays += 1;
  }

  function progress(s, position) {
    if (!(s.duration > 0)) return;
    var p = Math.min(100, (position / s.duration) * 100);
    if (p > s.maxPercent) s.maxPercent = p;
    for (var i = 0; i < QUARTILES.length; i++) {
      var q = QUARTILES[i];
      if (p >= q && !s.quarters[q]) { s.quarters[q] = true; send(s, s.muted(), 'q' + q); }
    }
  }

  function stopTimer(s) { if (s.timer) { clearInterval(s.timer); s.timer = null; } }

  // ---------------------------------------------------------------- video files
  function trackFile(v, videos) {
    if (v.__bhVideoTracked) return;
    v.__bhVideoTracked = true;
    var s = newSession(labelFor(v, videos), srcOf(v), v.autoplay === true);
    s.video = v;
    s.muted = function () { return !!(v.muted || v.volume === 0); };
    if (v.readyState >= 1 && isFinite(v.duration) && v.duration > 0) s.duration = v.duration;

    /* Count only the time the video was actually playing. */
    function accumulate() {
      if (!s.lastTick) return;
      var now = Date.now();
      if (!v.paused && !v.ended) s.watch += (now - s.lastTick) / 1000;
      s.lastTick = now;
    }

    function tick() {
      if (v.paused || v.ended) { stopTimer(s); return; }
      accumulate();
      progress(s, v.currentTime);
      if (Date.now() - s.lastProgressAt >= PROGRESS_EVERY_MS) { s.lastProgressAt = Date.now(); send(s, s.muted(), 'progress', true); }
    }

    v.addEventListener('play', function () {
      started(s);
      s.lastTick = Date.now();
      send(s, s.muted(), 'start');
      stopTimer(s);
      s.lastProgressAt = Date.now();
      s.timer = setInterval(tick, 1000);
    });
    v.addEventListener('timeupdate', function () { accumulate(); progress(s, v.currentTime); });
    v.addEventListener('pause', function () { accumulate(); stopTimer(s); });
    v.addEventListener('ended', function () {
      accumulate(); stopTimer(s);
      s.completed = true;
      s.maxPercent = 100;
      send(s, s.muted(), 'ended');
    });
    v.addEventListener('loadedmetadata', function () { if (isFinite(v.duration) && v.duration > 0) s.duration = v.duration; });

    /* On the React pages this script loads a moment after the page. A video that is already playing
       when the tracker arrives starts its session now (the first seconds are not counted). */
    if (!v.paused && !v.ended) {
      started(s);
      s.lastTick = Date.now();
      s.lastProgressAt = Date.now();
      s.timer = setInterval(tick, 1000);
    }
  }

  // ---------------------------------------------------------------- YouTube walkthroughs
  var ytCounter = 0;

  function trackYouTube(iframe) {
    if (iframe.__bhVideoTracked) return;
    iframe.__bhVideoTracked = true;
    var m = String(iframe.getAttribute('src') || '').match(/youtube(-nocookie)?\.com\/embed\/([A-Za-z0-9_-]{6,20})/);
    if (!m) return;
    var s = newSession('hero', 'https://www.youtube.com/embed/' + m[2], true);
    s.videoId = 'youtube:' + m[2];
    s.id = 'hero'; // the plan's own video, the same label as a video file in that place
    s.iframe = iframe;
    s.ytId = 'bh' + (++ytCounter);
    s.state = -1;      // YouTube: -1 unstarted, 1 playing, 2 paused, 0 ended
    s.lastPosition = null;
    s.muted = function () { return null; }; // the player does not report the mute state here

    /* The embed is made with autoplay, so the session starts with the click that opened it.
       If the player answers, its first "playing" report is that same start and is not counted twice. */
    started(s);
    s.awaitingFirstPlaying = true;
    send(s, null, 'start');

    function ask(func) {
      try { iframe.contentWindow.postMessage(JSON.stringify({ event: 'command', func: func, args: '' }), '*'); } catch (e) {}
    }
    try { iframe.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: s.ytId, channel: 'widget' }), '*'); } catch (e) {}
    s.timer = setInterval(function () { ask('getPlayerState'); ask('getCurrentTime'); ask('getDuration'); }, 1000);

    /* YouTube answers through window messages. */
    s.onMessage = function (data) {
      var info = data.info || {};
      if (typeof info.duration === 'number' && info.duration > 0) s.duration = info.duration;
      if (typeof info.playerState === 'number' && info.playerState !== s.state) {
        s.state = info.playerState;
        if (s.state === 1) { // playing
          if (s.awaitingFirstPlaying) s.awaitingFirstPlaying = false; else started(s);
          s.lastProgressAt = Date.now();
        } else if (s.state === 0) { // ended
          s.completed = true;
          s.maxPercent = 100;
          s.lastPosition = null;
          send(s, null, 'ended');
        } else {
          s.lastPosition = null;
        }
      }
      if (s.state === 1 && typeof info.currentTime === 'number') {
        if (s.lastPosition != null && info.currentTime > s.lastPosition && info.currentTime - s.lastPosition < 5) s.watch += info.currentTime - s.lastPosition;
        s.lastPosition = info.currentTime;
        progress(s, info.currentTime);
        if (Date.now() - s.lastProgressAt >= PROGRESS_EVERY_MS) { s.lastProgressAt = Date.now(); send(s, null, 'progress', true); }
      }
    };
  }

  try {
    window.addEventListener('message', function (event) {
      var data = event.data;
      if (typeof data === 'string') { try { data = JSON.parse(data); } catch (e) { return; } }
      if (!data || data.event !== 'infoDelivery' || !data.info) return;
      if (event.origin && !YT_ORIGIN.test(event.origin)) return;
      for (var i = 0; i < trackers.length; i++) {
        var t = trackers[i];
        if (t.iframe && t.iframe.contentWindow === event.source) { try { t.onMessage(data); } catch (e) {} return; }
      }
    });
  } catch (e) {}

  // ---------------------------------------------------------------- finding videos
  function scan() {
    try {
      var videos = [].slice.call(document.querySelectorAll('video'));
      for (var i = 0; i < videos.length; i++) trackFile(videos[i], videos);
      var frames = [].slice.call(document.querySelectorAll('iframe[src*="youtube.com/embed/"], iframe[src*="youtube-nocookie.com/embed/"]'));
      for (var j = 0; j < frames.length; j++) trackYouTube(frames[j]);
    } catch (e) {}
  }

  var scanQueued = false;
  function queueScan() {
    if (scanQueued) return;
    scanQueued = true;
    setTimeout(function () { scanQueued = false; scan(); }, 250);
  }

  /* When the visitor leaves or hides the page, every session that started is reported as left open. */
  var hidden = false;
  function leaving() {
    if (hidden) return;
    hidden = true;
    for (var i = 0; i < trackers.length; i++) {
      var s = trackers[i];
      if (!s.startedAt || s.completed) continue; // a video that ran to the end is complete
      try {
        if (s.video && s.lastTick && !s.video.paused && !s.video.ended) { s.watch += (Date.now() - s.lastTick) / 1000; s.lastTick = Date.now(); }
        send(s, s.muted(), 'left', true);
      } catch (e) {}
    }
  }

  try {
    document.addEventListener('visibilitychange', function () {
      // Back on the page: the session may go on, and it is reported as left open again when the visitor leaves.
      if (document.visibilityState === 'hidden') leaving(); else hidden = false;
    });
    window.addEventListener('pagehide', leaving);
  } catch (e) {}

  try {
    var start = function () {
      scan();
      try {
        if (window.MutationObserver) new MutationObserver(queueScan).observe(document.documentElement, { childList: true, subtree: true });
      } catch (e) {}
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
    else start();
  } catch (e) {}
})();
