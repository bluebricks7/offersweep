// addoffers: adds every offer on the page that is open (Chase, Amex, BofA, Citi, Wells Fargo, U.S. Bank).
// build.py also turns this file into the Firefox userscript. The part between ASK and END is left out there.
// Chrome on Android cuts off a pasted bookmark at about 5,000 characters, so names here are short.
// Lines that start with // are removed by build.py. Do not put a comment at the end of a line.
// Do not use the percent or hash characters, or two slashes in a row: they break a javascript: URL (write \x23 for a hash).

// W window, d document, S sessionStorage (holds the log)
void(async()=>{let W=window,d=document,S=sessionStorage;if(W.oS){W.oS();return}
let H=location.hostname,h=s=>H.endsWith(s+'.com'),w=t=>new Promise(r=>setTimeout(r,t)),D=new WeakSet,A=W.navigation,
// The label of a button, and querySelectorAll that also looks inside web components.
L=e=>(e.getAttribute('aria-label')||e.title||e.textContent||'').trim(),
q=(s,b=d,o=[])=>{o.push(...b.querySelectorAll(s));for(let e of b.querySelectorAll('*'))e.shadowRoot&&q(s,e.shadowRoot,o);return o},
// C: on Chase, B: on Bank of America.
U='button,a,[role=button]',C=h('.chase'),B=h('.bankofamerica'),X=/daily essentials|\b4 hours/i,
// Skip BofA "Daily Essentials" deals: they expire 4 hours after being activated.
K=e=>{if(!B)return 0;for(let p=e.parentElement;p&&p!=d.body&&p.querySelectorAll('button,.add-deal,.addDeal').length<2;p=p.parentElement)if(X.test(p.textContent))return 1;let l=9;for(let t of q('h1,h2,h3,h4,h5').filter(t=>t.compareDocumentPosition(e)&4).reverse())if(+t.tagName[1]<l){if(X.test(t.textContent))return 1;l=+t.tagName[1]}},
// Add buttons on the page: by known markup first, then by an exact label such as "Add offer".
F=()=>{let a=q(C?'[data-cy="commerce-tile-button"]':B?'.add-deal,.addDeal':'[data-testid="merchantOfferListAddButton"]');
if(!a.length)a=q(U).filter(e=>/^\+?\s*(add (this )?(offer|deal)|add to (list )?card|enroll in (this )?offer|activate (this )?(offer|deal))/i.test(L(e))||(h('.wellsfargo')||h('.usbank'))&&/^activate$/i.test(L(e)));
return a.filter(e=>(C||e.getClientRects().length)&&!e.disabled&&!K(e))},
P=u=>(''+u).replace(/^https?:..[^\/]+/,'').replace(/\?[^\x23]*/g,'').replace(/\d{3,}/g,'N').slice(0,90),
// Log kept across page loads, and the report shown when the bar is tapped. Long numbers are blanked out.
J=x=>{let l=(S.oL||'')+x+' > ';S.oL=l.length>1300?l.slice(0,600)+'...'+l.slice(-600):l},
R=()=>{let m={};for(let e of q(U+',[data-cy]'))for(let k of new Set([L(e),e.dataset.cy,e.dataset.testid]))if(k){k=k.replace(/\d+/g,'N').slice(0,40);m[k]=(m[k]||0)+1}
return[b.textContent,n,S.oL,H+P(location.href),JSON.stringify(Object.entries(m).filter(x=>x[1]>2).slice(0,40))].join('|')},
// n: clicks, x: batches in a row that did nothing, on: running, G: clicking has started, N: batch size.
// M: let the page change its own address. V: an address change that was held back.
n=0,x=0,z=0,on=1,G=0,M=!C,V='',Q=0,t0=0,Z=0,N=C?+S.oK||5:1,b=d.createElement('button'),T=t=>b.textContent=t,O=t=>{on=G=0;T(t+'. Tap for report')};
if(!(C||B||['.americanexpress','.citi','.wellsfargo','.usbank'].some(h))){alert('Open your bank offers page first');return}
b.style='position:fixed;left:9px;right:9px;bottom:9px;z-index:2147483647;padding:16px;border:0;border-radius:12px;background:darkgreen;color:white;font:16px sans-serif';
W.oS=()=>{on=1;n=x=z=0;D=new WeakSet;T('Starting')};
b.onclick=()=>{on?O('Stopped'):prompt('Copy this report',R())};
d.documentElement.append(b);T('Starting');
/*ASK*/if(!S.oP&&/(reload|lost) > $/.test(S.oL||'')){S.oP=1;prompt('Copy this and send it to Claude',R())}/*END*/
S.oL='';J('start '+N+(A?'':' nonav'));
// Stop the page from reloading itself while running, but always let a sign-out through.
A&&A.addEventListener('navigate',e=>{if(!G)return;let t=e.destination,s=t.sameDocument,k=e.cancelable&&!/(log|sign)(on|off|out)/i.test(t.url)&&(!s||!M&&e.hashChange);J((k?'held ':'went ')+e.navigationType+(s?' ':' PAGE ')+P(t.url));if(k){if(s)V=t.url;e.preventDefault()}});
W.addEventListener('pagehide',()=>{if(G){S.oK=25;J('reload')}});
// Count requests to the bank by status. This only reads timing entries. It does not touch the requests.
new PerformanceObserver(l=>{for(let r of l.getEntries())if(/fetch|xml/.test(r.initiatorType)&&r.startTime>=t0&&r.name.includes(H.split('.').slice(-2).join('.'))&&!/analytic|event|log|beacon/i.test(r.name)){let s=r.responseStatus||0;if(s<400)Q++;if(n<=N)J('req '+s+' '+P(r.name).slice(-45))}}).observe({type:'resource'});
// Main loop: click a batch, wait, go back to the list if the page left it, repeat.
for(;;)try{await w(700);if(!on)continue;
let m=F(),a=m.filter(e=>!D.has(e));
if(!a.length){if(z++<5)W.scrollTo(0,d.body.scrollHeight);else if(n&&!x){G=0;T('Done: '+n+' clicked. Refresh the page to check')}else O(n?'Some offers did not add':'No offers found');continue}
z=0;if(x>4||n>900){O('Clicks not adding offers');continue}
G=1;let u=location.href,v=location.hash,c=m.length,s=a.slice(0,N),r=c-s.length,l=a[a.length-1];
Q=0;t0=performance.now();J('click '+s.length+' of '+c);
for(let e of s){D.add(e);n++;e.click?e.click():e.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}))}
T('Adding: '+n+' clicked, '+(a.length-s.length)+' left. Tap to stop');
for(let i=0;i<14&&location.href==u&&F().length>r&&Q<s.length;i++)await w(300);
await w(900+Math.random()*900);if(!on)continue;
let f=F().length,j=!M&&V&&!Q&&f>=c;
if(j){J('follow');N=1;D=new WeakSet}
if(j||location.href!=u||C&&a.length>s.length&&!l.isConnected&&f<r/2){J('left');M=1;
let o=0,g=C&&!j&&!Z&&q(U).find(e=>/^(go )?back\b|all offers/i.test(L(e)));
for(let k of[g&&(()=>g.click()),C?async()=>{if(location.href==u&&V){location.href=V;await w(900)}location.hash=v}:()=>history.back()])if(k&&!o){await k();for(let i=0;i<14&&!o;i++){await w(500);o=location.href==u&&F().length>=r/2}if(!o)Z=1}
if(!o){S.oK=25;J('lost');O('Lost the list. Refresh and run again');continue}J('back')}
Q||j||F().length<c?x=0:x++
}catch(e){J('error '+e);O('Error')}})()
