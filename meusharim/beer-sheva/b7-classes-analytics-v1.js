(() => {
  'use strict';
  const root = '/meusharim/beer-sheva/';
  if (location.origin !== 'https://isnet.co.il' || !location.pathname.startsWith(root) ||
      window.top !== window || navigator.globalPrivacyControl === true ||
      navigator.doNotTrack === '1' || window.__b7ClassesGaStarted) return;
  window.__b7ClassesGaStarted = true;

  const id = 'G-WLEELK1WXG';
  const campaignKeys = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_id', 'utm_content', 'utm_term'];
  const canonPath = location.pathname === root + 'index.html' ? root : location.pathname;
  const view = new URL(canonPath, location.origin);
  const incoming = new URLSearchParams(location.search);
  for (const key of campaignKeys) {
    const value = incoming.get(key);
    if (value && value.length <= 100 && /^[\p{L}\p{N} ._~+\-]+$/u.test(value)) {
      view.searchParams.set(key, value);
    }
  }
  let referrer = '';
  try {
    const url = new URL(document.referrer);
    if (/^https?:$/.test(url.protocol)) {
      referrer = url.origin === location.origin ? url.origin + url.pathname : url.origin + '/';
    }
  } catch {}

  const classId = canonPath.match(/^\/meusharim\/beer-sheva\/classes\/([a-z0-9-]+)\.html$/i)?.[1];
  const data = {
    page_location: view.href,
    page_title: document.title,
    page_referrer: referrer,
    content_group: 'classes_beer_sheva',
  };
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  gtag('consent', 'default', {ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied'});
  gtag('js', new Date());
  gtag('config', id, {...data, send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false});
  gtag('event', 'page_view', {...data, send_to: id});

  function providerClick(event) {
    if (!event.isTrusted || (event.type === 'auxclick' && event.button !== 1)) return;
    const link = event.target.closest?.('a.detail-enroll[href]');
    if (!link) return;
    const destination = new URL(link.href);
    if (!/^https?:$/.test(destination.protocol) || destination.origin === location.origin) return;
    const registration = link.textContent.includes('הרשמ');
    gtag('event', registration ? 'class_registration_click' : 'class_provider_click', {
      ...data, send_to: id, provider_domain: destination.hostname,
      ...(classId ? {class_id: classId} : {}),
    });
  }
  document.addEventListener('click', providerClick, {capture: true, passive: true});
  document.addEventListener('auxclick', providerClick, {capture: true, passive: true});

  const tag = document.createElement('script');
  tag.async = true;
  tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
  document.head.append(tag);
})();
