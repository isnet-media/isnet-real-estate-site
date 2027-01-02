/* Temporary publisher-approved leisure guidance. Cleared only after an official policy review. */
(() => {
  'use strict';
  if (!document.querySelector('[data-isnet-guide-emergency]')) return;
  const action = /כרטיסים|רכיש[הת]|הזמנ[הת]|להרשמה|הרשמה|קניית|קנייה|booking|buy tickets/i;
  const destination = /(?:smarticket|eventim|leaan|bravo|tickets\.|\/order(?:[/?#]|$))/i;
  function update() {
    document.querySelectorAll('a[href],button,input[type="submit"]').forEach(el => {
      if (el.closest('[data-isnet-guide-emergency]') || el.dataset.isnetEmergencyPaused) return;
      const text = [el.textContent, el.value, el.getAttribute('aria-label'), el.getAttribute('title')].filter(Boolean).join(' ');
      if (!action.test(text) && !el.closest('#ticketLinks') && !(el.tagName === 'A' && destination.test(el.getAttribute('href') || ''))) return;
      el.dataset.isnetEmergencyPaused = 'true';
      el.setAttribute('aria-disabled', 'true');
      el.setAttribute('title', 'הפניה להזמנה מושהית עד לבדיקת הנחיות פיקוד העורף');
      if (el.tagName === 'A') {
        el.dataset.isnetEmergencyHref = el.getAttribute('href');
        el.removeAttribute('href');
        el.removeAttribute('target');
      } else el.disabled = true;
    });
    document.querySelectorAll('h1,h2,h3,p').forEach(el => {
      if (el.children.length || el.closest('[data-isnet-guide-emergency]')) return;
      const replacements = {'אירועים שמחכים לכם':'לוח האירועים — מידע לעיון', 'ערב של קולנוע.':'מידע על סרטים והקרנות', 'בחרו סרט. צפו בטריילר. מצאו את ההקרנה שלכם.':'לוחות המפעילים נשמרים לעיון; יש לבדוק את הנחיות החירום לפני כל יציאה.'};
      const text = el.textContent.trim();
      if (replacements[text]) el.textContent = replacements[text];
    });
  }
  document.addEventListener('click', event => {
    if (!event.target.closest?.('[data-isnet-emergency-paused]')) return;
    event.preventDefault(); event.stopImmediatePropagation();
  }, true);
  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true; queueMicrotask(() => { queued = false; update(); });
  }).observe(document.body, {childList:true,subtree:true});
  update();
})();
