/* Shared public navigation and advertising contact across ISNET city guides. */
(()=>{'use strict';if(document.getElementById('isnet-public-navigation'))return;const match=location.pathname.match(/\/(events-preview|meusharim|sports|bus)\/(ashdod|rishon-lezion|yavne|kiryat-gat|holon|herzliya)(?:\/|$)/)||location.pathname.match(/\/(bus|meusharim)\/(beer-sheva)(?:\/|$)/);if(!match)return;if(match[1]==='events-preview'&&!document.querySelector('script[data-isnet-rich-share]')){const s=document.createElement('script');s.dataset.isnetRichShare='1';s.src='/events-preview/shared/event-share.js?v=20261030-1';document.head.append(s)}const section=match[1],city=match[2],cities={'beer-sheva':{name:'באר שבע',in:'בבאר שבע',brand:'באר שבע נט',publisher:'https://www.b7net.co.il/'},herzliya:{name:'הרצליה',in:'בהרצליה',brand:'הרצליה נט',publisher:'https://www.herzliyanet.co.il/'},holon:{name:'חולון',in:'בחולון',brand:'חולון נט',publisher:'https://holonnet.co.il/'},'kiryat-gat':{name:'קריית גת',in:'בקריית גת',brand:'קריית גת נט',publisher:'https://kgatnet.co.il/'},ashdod:{name:'אשדוד',in:'באשדוד',brand:'אשדוד נט',publisher:'https://ashdodnet.com/'},'rishon-lezion':{name:'ראשון לציון',in:'בראשון לציון',brand:'ראשון נט',publisher:'https://www.rishonet.com/'},yavne:{name:'יבנה',in:'ביבנה',brand:'יבנה נט',publisher:'https://www.yavnenet.co.il/'}};const kgatClasses=section==='meusharim'&&city==='kiryat-gat',kgatReturn=city==='kiryat-gat'&&(section==='meusharim'||section==='events-preview'),c=cities[city],events='/events-preview/'+city+'/',classes='/meusharim/'+city+'/',food=events+'restaurants.html',home=section==='bus'?'/bus/'+city+'/':section==='meusharim'?classes:section==='sports'?'/sports/'+city+'/':location.pathname.endsWith('/restaurants.html')?food:events;const style=document.createElement('style');style.textContent=`
.isnet-public-navigation{box-sizing:border-box;position:sticky!important;top:0!important;z-index:10000;background:#171c1c;color:#f5f1e7;border-block:1px solid #bfa57055;direction:rtl;font:600 14px/1.45 Arial,sans-serif;width:100%;isolation:isolate}.isnet-public-navigation .isnet-public-navigation__inner{box-sizing:border-box;max-width:1380px;margin:auto;padding:10px 22px;display:flex;align-items:center;justify-content:center;gap:10px 22px;flex-wrap:wrap}.isnet-public-navigation a,.isnet-public-navigation button{box-sizing:border-box;color:#f5f1e7;text-decoration:none;font:inherit;white-space:nowrap;min-height:42px;display:inline-flex;align-items:center;justify-content:center;padding:8px 4px;border:0;background:transparent;cursor:pointer}.isnet-public-navigation a:hover{color:#e2c38a}.isnet-public-navigation button[data-isnet-marketing-open]{background:#e2c38a;color:#18201c;border:1px solid #e2c38a;padding:8px 20px;border-radius:8px;font-weight:700}.isnet-public-navigation :focus-visible,#isnet-marketing-dialog :focus-visible{outline:3px solid #66d8d2;outline-offset:3px}#isnet-marketing-dialog{box-sizing:border-box;direction:rtl;width:460px;max-width:calc(100% - 28px);max-height:calc(100dvh - 40px);overflow:auto;border:1px solid #d2b478;border-radius:16px;padding:30px 24px;background:#171c1c;color:#f5f1e7;text-align:center;font:17px/1.7 Arial,sans-serif;box-shadow:0 20px 80px #0007}#isnet-marketing-dialog::backdrop{background:#000a}#isnet-marketing-dialog h2{font:700 26px/1.4 Arial,sans-serif;color:#e2c38a;margin:0 0 20px}#isnet-marketing-dialog p{font:17px/1.7 Arial,sans-serif;color:#f5f1e7;margin:12px 0}#isnet-marketing-dialog .isnet-marketing-name{font-size:24px;font-weight:700;color:#e2c38a;text-decoration:none}#isnet-marketing-dialog .isnet-marketing-contact{display:block;color:#f5f1e7;padding:8px;min-height:44px;font-size:19px;text-decoration:underline;text-underline-offset:4px}#isnet-marketing-dialog button{margin-top:20px;padding:9px 25px;min-height:44px;background:transparent;color:#f5f1e7;border:1px solid #bfa570;border-radius:8px;font:16px Arial,sans-serif;cursor:pointer}@media(max-width:600px){.isnet-public-navigation .isnet-public-navigation__inner{padding:8px 10px;gap:2px 15px}.isnet-public-navigation a{font-size:13px;min-height:38px}.isnet-public-navigation button{font-size:13px;min-height:38px;padding:7px 14px}#isnet-marketing-dialog{padding:25px 20px}}
body>header,body>.siteTopbar,.sat-header,.cinemaTop{position:relative!important;top:auto!important}.isnet-public-navigation button[data-isnet-share-open]{border:1px solid #bfa57088;border-radius:8px;padding-inline:17px}.isnet-share-dialog{direction:rtl;box-sizing:border-box;width:440px;max-width:calc(100% - 28px);border:1px solid #d2b478;border-radius:16px;padding:28px;background:#171c1c;color:#f5f1e7;text-align:center;font:17px/1.6 Arial,sans-serif}.isnet-share-dialog::backdrop{background:#000a}.isnet-share-dialog h2{color:#e2c38a;margin:0 0 18px;font-size:25px}.isnet-share-dialog input{box-sizing:border-box;width:100%;padding:12px;color:#171c1c;background:#fff;border-radius:6px;border:0;font:15px Arial,sans-serif}.isnet-share-dialog button{padding:10px 18px;min-height:44px;margin:15px 5px 0;background:#e2c38a;color:#171c1c;border:0;border-radius:7px;font:16px Arial,sans-serif;cursor:pointer}.isnet-share-dialog [role=status]{min-height:25px;font-size:14px}.isnet-public-navigation~*{scroll-margin-top:100px}
`;if(section==='events-preview'){
 document.documentElement.classList.add('isnet-events-shell');
 style.textContent+=`.isnet-events-shell .siteTopbar{position:sticky!important;top:var(--isnet-public-nav-height,64px)!important;z-index:9999!important}.isnet-events-shell{scroll-padding-top:calc(var(--isnet-public-nav-height,64px) + 90px)}.isnet-events-shell img[src*="/shared/publishers/"]{background:#fff;border-radius:6px;padding:5px;box-sizing:border-box;object-fit:contain}`;
}document.head.append(style);document.querySelectorAll('.isnetAdvertise').forEach(el=>el.remove());const nav=document.createElement('nav');nav.id='isnet-public-navigation';nav.className='isnet-public-navigation';nav.setAttribute('aria-label','ניווט באתרי '+c.name);nav.innerHTML='<div class="isnet-public-navigation__inner"><a href="'+home+'">'+(kgatClasses?'עמוד הבית של החוגים':'עמוד הבית')+'</a>'+(section==='meusharim'&&city==='beer-sheva'?'<a href="'+classes+'catalog.html">כל החוגים</a><a href="'+classes+'chugim.html">תחומים</a>':'')+'<a href="'+events+'">מה עושים '+c.in+'</a><a href="'+c.publisher+'"'+(kgatReturn?'>חזרה לעמוד הבית של '+c.brand:' target="_blank" rel="noopener">'+c.brand+' ↗')+'</a><button type="button" data-isnet-share-open aria-haspopup="dialog">שיתוף</button><button type="button" data-isnet-marketing-open aria-haspopup="dialog">לפרסום באתר</button></div>';document.body.prepend(nav);
if(section==='events-preview'){
 const measure=()=>document.documentElement.style.setProperty('--isnet-public-nav-height',nav.getBoundingClientRect().height+'px');measure();
 if(typeof ResizeObserver!=='undefined')new ResizeObserver(measure).observe(nav);
 window.addEventListener('resize',measure,{passive:true});
}
const foodDialog=document.querySelector('#foodDetail');if(foodDialog){const copy=nav.cloneNode(true);copy.removeAttribute('id');foodDialog.prepend(copy)}let dialog,opener;document.addEventListener('click',event=>{const button=event.target.closest('[data-isnet-marketing-open]');if(!button)return;opener=button;if(!dialog){dialog=document.createElement('dialog');dialog.id='isnet-marketing-dialog';dialog.setAttribute('aria-labelledby','isnet-marketing-title');dialog.innerHTML='<h2 id="isnet-marketing-title">לפרסום באתר</h2><p>מנהלת שיווק פרסום וקידום עסקים - רשת האתרים של ישראל נט</p><p><a class="isnet-marketing-name" href="mailto:elda@isnet.co.il">אלדה נתנאל</a></p><a class="isnet-marketing-contact" href="mailto:elda@isnet.co.il"><bdi>elda@isnet.co.il</bdi></a><a class="isnet-marketing-contact" href="tel:0507870908"><bdi>050-7870908</bdi></a><button type="button">סגירה</button>';document.body.append(dialog);dialog.querySelector('button').addEventListener('click',()=>dialog.close());dialog.addEventListener('close',()=>opener.focus({preventScroll:true}));dialog.addEventListener('click',e=>{if(e.target!==dialog)return;const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()})}dialog.showModal()});let shareDialog,shareOpener;document.addEventListener('click',async event=>{const button=event.target.closest('[data-isnet-share-open]');if(!button)return;shareOpener=button;const url=location.href,title=document.title;if(navigator.share){try{await navigator.share({title,url});return}catch(error){if(error.name==='AbortError')return}}if(!shareDialog){shareDialog=document.createElement('dialog');shareDialog.className='isnet-share-dialog';shareDialog.setAttribute('aria-labelledby','isnet-share-title');shareDialog.innerHTML='<h2 id="isnet-share-title">שיתוף העמוד</h2><input readonly dir="ltr" aria-label="קישור לשיתוף"><div role="status" aria-live="polite"></div><button type="button" data-copy-link>העתקת קישור</button><button type="button" data-close-share>סגירה</button>';document.body.append(shareDialog);shareDialog.querySelector('[data-close-share]').addEventListener('click',()=>shareDialog.close());shareDialog.addEventListener('close',()=>shareOpener.focus({preventScroll:true}));shareDialog.querySelector('[data-copy-link]').addEventListener('click',async()=>{const input=shareDialog.querySelector('input'),status=shareDialog.querySelector('[role=status]');try{await navigator.clipboard.writeText(input.value);status.textContent='הקישור הועתק'}catch{input.focus();input.select();status.textContent='סמנו והעתיקו את הקישור המוצג'}})}shareDialog.querySelector('input').value=url;shareDialog.querySelector('[role=status]').textContent='';shareDialog.showModal()});
})();


/* Keyboard bypass and accessibility information for the shared city guides. */
(() => {
  'use strict';
  const guide = /^\/events-preview\/(?:ashdod|beer-sheva|rishon-lezion|yavne|holon|kiryat-gat)(?:\/|$)/;
  if (!guide.test(location.pathname)) return;

  function addAccessibility() {
    const main = document.querySelector('main, [role="main"]');
    if (main && !document.querySelector('#isnet-guide-skip')) {
      if (!main.id) main.id = 'isnet-guide-main';
      if (!main.hasAttribute('tabindex')) main.tabIndex = -1;

      const skip = document.createElement('a');
      skip.id = 'isnet-guide-skip';
      skip.href = '#' + encodeURIComponent(main.id);
      skip.textContent = 'דילוג לתוכן הראשי';
      skip.addEventListener('click', event => {
        event.preventDefault();
        main.focus({preventScroll: true});
        main.scrollIntoView({block: 'start'});
      });
      const style = document.createElement('style');
      style.textContent = '#isnet-guide-skip{position:fixed;inset-block-start:12px;inset-inline-start:12px;z-index:2147483647;background:#fff;color:#15212c;padding:.65rem 1rem;border-radius:6px;font:600 1rem/1.5 system-ui,sans-serif}#isnet-guide-skip:not(:focus){clip-path:inset(50%);width:1px;height:1px;padding:0;overflow:hidden;white-space:nowrap}#isnet-guide-skip:focus{outline:3px solid #15212c;outline-offset:2px}';
      document.head.append(style);
      document.body.prepend(skip);
    }

    const path = '/events-preview/accessibility.html';
    if (document.querySelector('a[href="' + path + '"]')) return;
    const footer = document.querySelector('body > footer') || document.createElement('footer');
    if (!footer.isConnected) {
      footer.style.cssText = 'padding:12px 16px;text-align:center';
      document.body.append(footer);
    }
    const link = document.createElement('a');
    link.href = path;
    link.textContent = 'הצהרת נגישות';
    link.style.cssText = 'display:inline-block;margin:6px 12px;color:inherit;text-decoration:underline;text-underline-offset:.2em';
    footer.append(link);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', addAccessibility, {once: true});
  } else {
    addAccessibility();
  }
})();
