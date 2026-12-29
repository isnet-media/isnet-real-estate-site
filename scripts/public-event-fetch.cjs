// Use the same identified, bounded HTTPS client as check_events_health.py.
// Keep the response status so a denied probe can never count as success.
const {promisify}=require('node:util');
const run=promisify(require('node:child_process').execFile);

module.exports=async function monitorFetch(url,{signal,cache}={}){
  const target=new URL(url);
  if(target.origin!=='https://isnet.co.il'||!target.pathname.startsWith('/events-preview/'))
    throw Error('Outside public event monitor scope');
  const args=['--silent','--show-error','--proto','=https','--max-time','25',
    '--user-agent','ISNET-Events-Health/1.0 (+https://isnet.co.il/)',
    '--write-out','\\n%{http_code} %{content_type}'];
  if(cache==='no-store')args.push('--header','Cache-Control: no-cache');
  const {stdout}=await run('curl',[...args,target.href],
    {signal,encoding:'buffer',maxBuffer:32*1024*1024});
  const split=stdout.lastIndexOf(10);
  const meta=stdout.subarray(split+1).toString();
  if(split<0||!/^\d{3} /.test(meta))throw Error('Missing HTTP response metadata');
  const status=Number(meta.slice(0,3));
  return new Response([204,205,304].includes(status)?null:stdout.subarray(0,split),
    {status,headers:{'content-type':meta.slice(4)}});
};
