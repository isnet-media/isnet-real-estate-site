'use strict';
const fs=require('node:fs'), path=require('node:path');
const artifact=process.argv[2];
if(!artifact) throw Error('Specify the staged Pages directory');
const root=path.join(artifact,'meusharim','beer-sheva');
const base='/meusharim/beer-sheva/';
fs.copyFileSync(path.join(root,'b7.css'),path.join(root,'b7-nav-v1.css'));
const script='<script defer src="/assets/isnet-top-navigation.js?v=b7-meusharim-1"></script>';
const analytics='<script defer src="'+base+'b7-classes-analytics-v1.js"></script>';
const events='/events-preview/beer-sheva/', news='https://www.b7net.co.il/';
const crumb='<noscript><nav class="b7-nav-noscript" aria-label="ניווט באתרי באר שבע"><a href="'+base+'">עמוד הבית</a><a href="'+base+'catalog.html">כל החוגים</a><a href="'+base+'chugim.html">תחומים</a><a href="'+events+'">מה עושים בבאר שבע</a><a href="'+news+'">באר שבע נט</a></nav></noscript>';
function mobile(active){
 const links=[['','ראשי','⌂'],['chugim.html','תחומים','✦'],['catalog.html','כל החוגים','▦']];
 return '<nav aria-label="ניווט מהיר" class="mobile-nav">'+links.map(([route,label,icon])=>'<a href="'+base+route+'"'+(route===active?' aria-current="page"':'')+'><span aria-hidden="true">'+icon+'</span>'+label+'</a>').join('')+'</nav>';
}
function apply(h,p){
 const relative=path.relative(root,p).replaceAll('\\','/');
 const active=relative==='index.html'?'':relative==='catalog.html'||relative==='chugim.html'?relative:null;
 if(!h.includes('</head>')||!h.includes('</body>')||!/<body\b[^>]*>/i.test(h))throw Error('Missing HTML shell: '+relative);
 h=h.replace(/<script\b[^>]*src="\/assets\/isnet-top-navigation\.js[^"]*"[^>]*>\s*<\/script>/gi,'')
      .replace(/<script\b[^>]*src="\/meusharim\/beer-sheva\/b7-classes-analytics-v1\.js"[^>]*>\s*<\/script>/gi,'')
      .replace(/<noscript><nav class="b7-nav-noscript"[\s\S]*?<\/nav><\/noscript>/g,'')
      .replace(/<nav\b[^>]*class="mobile-nav"[^>]*>[\s\S]*?<\/nav>/gi,'')
      .replace(/<body\b([^>]*)>/i,(_,attrs)=>{
        const a=/\bclass="([^"]*)"/.test(attrs)?attrs.replace(/\bclass="([^"]*)"/,(_,names)=>'class="'+[...new Set((names+' b7-meusharim').trim().split(/\s+/))].join(' ')+'"'):attrs+' class="b7-meusharim"';
        return '<body'+a+'>'+crumb;
      })
      .replace(/\bb7\.css(?=")/g,'b7-nav-v1.css')
      .replace('</head>',script+analytics+'</head>')
      .replace('</body>',mobile(active)+'</body>')
      .replace(/(<a\b(?=[^>]*\bclass="brandlock")[^>]*\bhref=")(?:\.\/|\/meusharim\/beer-sheva\/)index\.html"/g,'$1'+base+'"');
 // Keep the shared city-wordmark links in the same browsing context.
 h=h.replace(/<a\b[^>]*\bclass="(?:publisher-logo|events-logo-link)"[^>]*>/g,tag=>tag.replace(/\s+target="_blank"/g,''));
 return h;
}
function files(d){return fs.readdirSync(d,{withFileTypes:true}).flatMap(x=>x.isDirectory()?files(path.join(d,x.name)):x.name.endsWith('.html')?[path.join(d,x.name)]:[]);}
if(!fs.existsSync(path.join(root,'b7-classes-analytics-v1.js')))throw Error('Missing Beer Sheva classes analytics asset');
let n=0;
for(const p of files(root)){
 const h=apply(fs.readFileSync(p,'utf8'),p);
 if(apply(h,p)!==h)throw Error('Navigation transform is not idempotent: '+p);
 if((h.match(/isnet-top-navigation\.js/g)||[]).length!==1||(h.match(/b7-classes-analytics-v1\.js/g)||[]).length!==1||(h.match(/class="mobile-nav"/g)||[]).length!==1||!h.includes('class="b7-nav-noscript"'))throw Error('Incomplete navigation: '+p);
 fs.writeFileSync(p,h);n++;
}
if(!n)throw Error('No Beer Sheva catalog pages staged');
console.log('Verified shared and mobile navigation on '+n+' Beer Sheva catalog pages.');
