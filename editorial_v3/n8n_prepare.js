// n8n Code node, one item. No external modules, env access, or network.
const {source_url, original_title} = $json;
const bad = /[<>\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u;
if (typeof source_url !== 'string' || !/^https?:\/\/[^\s]+$/i.test(source_url)
    || typeof original_title !== 'string' || !original_title.trim()
    || original_title.length > 500 || bad.test(original_title)
    || /ZXNEXUS/i.test(original_title)) throw new Error('Bad draft');
const known = 'BTC ETH SOL BNB XRP ADA DOGE DOT AVAX LINK LTC BCH XMR ZEC USDT USDC DAI TON SUI AAVE UNI NEAR ATOM NVDA AAPL MSFT TSLA AMZN GOOGL META SPY QQQ IBIT'.split(' ').sort((a,b)=>b.length-a.length);
const ticker = new RegExp('(?<![\\p{L}\\p{N}_$])(?:\\$[A-Z][A-Z0-9]{0,9}|[A-Z][A-Z0-9]{1,9}/[A-Z][A-Z0-9]{1,9}|'+known.join('|')+')(?![\\p{L}\\p{N}_])','gu');
const markers=[];
const protected_title=original_title.replace(ticker,value=>{
  const n=markers.length;
  if(n>=676) throw new Error('Too many markers');
  const marker='ZXNEXUS'+String.fromCharCode(65+Math.floor(n/26))+String.fromCharCode(65+n%26)+'XZ';
  markers.push({marker,value}); return marker;
});
if(protected_title.length>500) throw new Error('Protected title exceeds gateway limit');
const id='nexusv3_'+Date.now()+'_'+$execution.id+'_'+$itemIndex;
if(!/^[A-Za-z0-9_-]{20,80}$/.test(id)) throw new Error('Invalid request ID');
return {json:{source_url,original_title,protected_title,markers,id}};
