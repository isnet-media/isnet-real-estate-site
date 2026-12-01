/* Count one guide entry, without observing route filters, clicks or search. */
(() => {
  const root = '/events-preview/beer-sheva/';
  if (location.origin !== 'https://isnet.co.il' || !location.pathname.startsWith(root) ||
      window.top !== window || navigator.globalPrivacyControl === true ||
      document.getElementById('b7-guide-page-view')) return;
  const path = location.pathname.replace(/\/index\.html$/, '/');
  if (!/^\/[a-z0-9_./%-]+$/i.test(path)) return;
  const view = new URL(path, location.origin);
  const categories = new Set(['stage','music','theatre','standup','dance','kids','lecture','exhibition','community','seniors','sport','other','nature','must-see','culture','parks','cinema','food']);
  const category = new URLSearchParams(location.search).get('category');
  if (categories.has(category) && /\/(category|places)\.html$/.test(path)) view.searchParams.set('category',category);
  const url = new URL('/assets/b7-guide-page-view.html', location.origin);
  url.searchParams.set('page',view.pathname+view.search);
  const frame = document.createElement('iframe');
  frame.id = 'b7-guide-page-view';
  frame.hidden = true;
  frame.title = 'מדידת שימוש';
  frame.tabIndex = -1;
  frame.setAttribute('aria-hidden','true');
  frame.referrerPolicy = 'no-referrer';
  frame.src = url.href;
  document.body.append(frame);
})();
