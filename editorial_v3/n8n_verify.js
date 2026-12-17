// n8n Code node, one item. Validate provider contract before restoring ticker markers.
const prev=$('Prepare request').item.json;
const a=$json;
const bad=/[<>\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u;
if(a.ok!==true||a.id!==prev.id||a.original_title!==prev.protected_title
  ||a.provider!=='google_apps_script_languageapp'||a.review_required!==true
  ||a.sent!==false||a.publication_enabled!==false||typeof a.translated_title!=='string'
  ||a.translated_title.length>1000||bad.test(a.translated_title)||!/[А-Яа-яЁё]/.test(a.translated_title))
  throw new Error('Translation rejected');
const markers=new Map(prev.markers.map(x=>[x.marker,x.value]));
const counts=new Map();
const translated_title=a.translated_title.replace(/ZXNEXUS[A-Z]{2}XZ/g,m=>{
  if(!markers.has(m)) throw new Error('Unknown ticker marker');
  counts.set(m,(counts.get(m)||0)+1);
  return markers.get(m);
});
if([...markers.keys()].some(m=>counts.get(m)!==1)||/ZXNEXUS/i.test(translated_title)) throw new Error('Ticker marker changed or duplicated');
const known='BTC ETH SOL BNB XRP ADA DOGE DOT AVAX LINK LTC BCH XMR ZEC USDT USDC DAI TON SUI AAVE UNI NEAR ATOM NVDA AAPL MSFT TSLA AMZN GOOGL META SPY QQQ IBIT'.split(' ').sort((a,b)=>b.length-a.length);
const tickers=s=>(s.match(new RegExp('(?<![\\p{L}\\p{N}_$])(?:\\$[A-Z][A-Z0-9]{0,9}|[A-Z][A-Z0-9]{1,9}/[A-Z][A-Z0-9]{1,9}|'+known.join('|')+')(?![\\p{L}\\p{N}_])','gu'))||[]).sort();
if(JSON.stringify(tickers(prev.original_title))!==JSON.stringify(tickers(translated_title))) throw new Error('Ticker substitution or insertion');
// Strict literal digits, currency and percentage markers; formatting changes may be rejected.
// Exclude tickers containing digits: their integrity was verified above.
const numeric=s=>(s.replace(new RegExp('(?<![\\p{L}\\p{N}_$])(?:\\$[A-Z][A-Z0-9]{0,9}|[A-Z][A-Z0-9]{1,9}/[A-Z][A-Z0-9]{1,9}|'+known.join('|')+')(?![\\p{L}\\p{N}_])','gu'),'').match(/[+−-]?\s*[$€£]?\s*\d+(?:[.,]\d+)*(?:\s*%)?/g)||[]).map(x=>x.replace(/\s/g,'').replace(/−/g,'-'));
if(JSON.stringify(numeric(prev.original_title))!==JSON.stringify(numeric(translated_title))) throw new Error('Numeric or currency mismatch');
if(translated_title.length>1000||bad.test(translated_title)) throw new Error('Restored title rejected');
// No publication path; the SQL function pins HOLD and does not change originals.
return {json:{source_url:prev.source_url,original_title:prev.original_title,id:prev.id,translated_title}};
