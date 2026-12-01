const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const origin='https://isnet.co.il';
const loader=fs.readFileSync('assets/b7-guide-analytics.js','utf8');
const frame=fs.readFileSync('assets/b7-guide-page-view.html','utf8').match(/<script>\n([\s\S]*?)<\/script>/)[1];
function run(script,path,search,{direct=false,gpc=false,site=origin}={}){
  const nodes=[];
  const win={frameElement:{id:'b7-guide-page-view'}};
  win.top=direct?win:{};
  const d={title:'guide',getElementById:id=>nodes.find(n=>n.id===id),createElement:()=>({setAttribute(){}}),body:{append:n=>nodes.push(n)},head:{append:n=>nodes.push(n)}};
  const ctx={window:win,document:d,navigator:{globalPrivacyControl:gpc},location:{origin:site,pathname:path,search},URL,URLSearchParams};
  for(let i=0;i<2;i++) vm.runInNewContext(script,ctx);
  return {nodes,layer:Array.from(win.dataLayer??[],x=>Array.from(x))};
}
const root='/events-preview/beer-sheva/';
const first=run(loader,root+'category.html','?category=stage&q=PRIVATE&to=PRIVATE',{direct:true});
assert.equal(first.nodes.length,1);
const serialized=new URL(first.nodes[0].src);
assert.equal(serialized.searchParams.get('page'),root+'category.html?category=stage');
assert.equal(first.nodes[0].referrerPolicy,'no-referrer');
assert.equal(first.nodes[0].hidden,true);
const result=run(frame,'/assets/b7-guide-page-view.html',serialized.search);
assert.equal(result.nodes.length,1);
assert.equal(result.layer[2][2].send_page_view,false);
assert.equal(result.layer.filter(x=>x[0]==='event').length,1);
assert.equal(result.layer[3][1],'page_view');
assert.equal(result.layer[3][2].page_location,origin+root+'category.html?category=stage');
assert.equal(result.layer[3][2].send_to,'G-WLEELK1WXG');
assert.equal(result.layer[3][2].page_referrer,'');
assert.ok(!JSON.stringify(result).includes('PRIVATE'));
for(const p of ['/events-preview/holon/','/events-preview/beer-sheva/%2e%2e/ashdod/',root+'?category=stage',root+'category.html?category=unexpected',root+'?query=PRIVATE']){
  assert.equal(run(frame,'/assets/b7-guide-page-view.html','?page='+encodeURIComponent(p)).layer.length,0,p);
}
assert.equal(run(frame,'/assets/b7-guide-page-view.html',serialized.search,{direct:true}).layer.length,0);
assert.equal(run(loader,root,'',{direct:true,gpc:true}).nodes.length,0);
assert.equal(run(loader,'/events-preview/holon/','',{direct:true}).nodes.length,0);
assert.equal(run(loader,root,'',{direct:true,site:'https://other.invalid'}).nodes.length,0);
const movie=run(loader,root+'movies/our-loves/index.html','?id=PRIVATE',{direct:true});
assert.equal(new URL(movie.nodes[0].src).searchParams.get('page'),root+'movies/our-loves/');
console.log('Beer Sheva Analytics: one tagged view, privacy and city scope verified');
