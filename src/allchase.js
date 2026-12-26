// allchase: adds every offer on every card in Chase's offers picker.
// Chrome on Android cuts off a pasted bookmark at about 5,000 characters, so names here are short.
// Lines that start with // are removed by build.py. Do not put a comment at the end of a line.
// Do not use the percent or hash characters, or two slashes in a row: they break a javascript: URL (write \x23 for a hash).

// W window, d document, S sessionStorage (holds the log), O location
void(async()=>{let W=window,d=document,S=sessionStorage,O=location;
if(!/^secure\w*\.chase\.com$/.test(O.hostname)||W.oS){alert('Log in to Chase and refresh the page, then run this');return}
// on: running. G: clicking has started. Q/X: offer requests that worked/failed since the last batch.
// n: offers added in total, c: on this card, x: refused, E: cards with no offers, N: batch size.
// K: how the picker looks for the current card, C: card number, M: number of cards, Z: current card unknown.
let on=W.oS=1,G=0,Q=0,X=0,t0=0,n=0,c=0,x=0,E=0,N=10,K='',C=1,M=0,Z=0,V='[data-cy=commerce-tile',b=d.createElement('button'),
T=t=>b.textContent=t,
// Wait, and stop here if the bar was tapped.
w=async t=>{await new Promise(r=>setTimeout(r,t));if(!on)throw'Stopped'},
g=(e,a)=>e.getAttribute(a)||'',
L=e=>(g(e,'label')||g(e,'aria-label')||e.textContent).trim(),
// querySelectorAll that also looks inside web components.
q=(s,b=d,o=[])=>{o.push(...b.querySelectorAll(s));for(let e of b.querySelectorAll('*'))e.shadowRoot&&q(s,e.shadowRoot,o);return o},
// All offer tiles.
A=()=>q(V+']'),
// Add buttons on tiles that are not added yet.
F=()=>q(V+'-button]'),
// An id for the offer, so one that keeps failing is only tried 3 times.
I=e=>{let t=e.closest(V+']')||e;return t.id||L(t).replace(/^\d+ of \d+/,'')},
// The card picker (new and old Chase design), and what it currently shows.
B=()=>q('[data-testid=account-selector-trigger],\x23select-credit-card-account')[0],
cur=(t=B())=>t&&t.value+g(t,'aria-label')+t.textContent,
key=e=>L(e).replace(/selected|\W/gi,''),
// Cards in the picker, without closed ones.
opt=()=>{let t=B(),a=q('[role=option][data-testid*=account-option]');for(let r of[t,t?.shadowRoot,t&&d.getElementById(g(t,'aria-controls'))])if(r)a.push(...q('mds-select-option,[role=option]',r));return[...new Set(a)].filter(e=>!/true/.test(g(e,'aria-disabled')+g(e,'inactive'))&&(e.tagName[0]=='M'?!e.hidden:e.getClientRects().length))},
open=async()=>{let o=opt(),t=B();if(!o.length&&t){t.click();for(let i=0;i<20&&!o.length;i++){await w(250);o=opt()}}return o},
// Is the list of offers on screen?
hub=()=>/offer-hub/.test(O.hash)&&(!K||B())&&A().length,
U=async k=>{while(k--){await w(500);if(hub())return 1}},
// Log kept across page loads, and the report shown when the bar is tapped. Long numbers are blanked out.
J=x=>S.oL=((S.oL||'')+x+' > ').slice(-900),
R=()=>[b.textContent,S.oL,A().length,F().length,[...new Set(q('[id*=ccount],[data-testid*=ccount],[role=option],select').map(e=>[e.tagName,e.id,e.dataset.testid,g(e,'role')].join('.')))].slice(0,30)].join('|').replace(/\d{3,}/g,'N'),
// Switch to a card, then wait until its list replaces the old one.
pick=async k=>{let e=(await open()).find(e=>key(e)==k),f=()=>A().slice(0,6).map(I)+F().length,p=f(),o=cur()+O.hash;if(e){e.click();await w(2500);for(let i=0;i<20&&(f()==p||!hub());i++)await w(500);await w(700);K=cur()}if(!e||K+O.hash==o&&f()==p){if(!Z)throw'Could not switch cards';Z=0}},
// Add every offer on the card that is open.
card=async k=>{let Y={},h=0,z=0,r=0,H='Card '+C+(M?' of '+M:'')+': ';c=0;J(H);
for(;;){await w(700);
// Chase sometimes shows an error with a "Try again" link.
if(!hub()){let e=q('a,button').find(e=>/^try again$/i.test(L(e)));if(e&&r++<3){e.click();z=0;await w(2e3)}if(z++>10){J('none');E++;return}continue}
let u={},a=F().filter(e=>{let i=I(e);return(Y[i]||0)<3&&!u[i]&&(u[i]=1)});
// Nothing left to add in view: scroll until Chase stops loading more.
if(!a.length||c>900){let t=A();if(t.length>h){h=t.length;z=0}else if(++z>7){let f=new Set(F().map(I)).size;x+=f;n-=f;J(c+' added '+f+' not');return}
T(H+c+' added, looking for more');t[t.length-1].scrollIntoView({block:z&1?'end':'start'});z&1&&W.scrollTo(0,d.body.scrollHeight);continue}
// Click a batch, then wait for the requests to finish.
z=h=0;G=1;let v=O.hash,s=a.slice(0,N),p=0,l=0;Q=X=0;t0=performance.now();
for(let e of s){let i=I(e);if(!Y[i]){n++;c++}Y[i]=(Y[i]||0)+1;e.dispatchEvent(new MouseEvent('click',{bubbles:1,cancelable:1}))}
T(H+c+' added, '+(a.length-s.length)+' left. Tap to stop');
for(let i=0;i<24&&!(i>2&&Q>=s.length)&&i-l<7;i++){await w(300);if(Q+X!=p){p=Q+X;l=i}}
J(s.length+' clicked '+Q+' ok '+X+' bad');if(X>s.length/2)N=N>>1||1;
await w(700);
// Chase opens a confirmation page after an add, so go back to the list.
if(!/offer-hub/.test(O.hash)){O.hash=v;if(!await U(30))throw'Lost the list'}
// Chase can fall back to the first card after going back. Pick the right one again.
if(k&&K){for(let i=0;i<6&&cur()!=K;i++)await w(400);if(cur()!=K)await pick(k)}
}};
b.style='position:fixed;left:0;right:0;bottom:0;z-index:2147483647;padding:18px;border:0;background:darkgreen;color:white;font:16px sans-serif';
b.onclick=()=>on?on=0:prompt('Copy this report',R());
d.documentElement.append(b);T('Opening your offers');J('start');
// Stop the page from reloading itself while running, but always let a sign-out through.
W.navigation?.addEventListener('navigate',e=>{let t=e.destination,u=t.url;if(on&&G&&!t.sameDocument&&e.cancelable&&!/(log|sign)(on|off|out)/i.test(u)){J('held '+u.split('?')[0].slice(-40));e.preventDefault()}});
W.addEventListener('pagehide',()=>on&&J('reload'));
// Count offer requests by status. This only reads timing entries. It does not touch the requests.
new PerformanceObserver(l=>{for(let r of l.getEntries())if(/fetch|xml/.test(r.initiatorType)&&r.startTime>=t0&&/offer/i.test(r.name))(r.responseStatus||0)<400?Q++:X++}).observe({type:'resource'});
try{
if(!/offer-hub/.test(O.hash)){O.hash='\x23/dashboard/merchantOffers/offer-hub';await w(3e3)}
if(!hub()&&!await U(50))throw'Could not open your offers';
await w(1e3);K=cur();let y=[],k='',a;
for(;;){await card(k);
if(!a){let o=await open(),t=B(),e=o.filter(e=>g(e,'aria-selected')=='true'||t&&(t.value?t.value==g(e,'value'):key(t).includes(key(e))));
a=[...new Set(o.map(key))];M=a.length;if(!M)throw'No card picker found';
e.length==1?y.push(key(e[0])):Z=1}
k=a.find(e=>!y.includes(e));if(!k)break;
y.push(k);C=y.length;T('Switching to card '+C+' of '+M);await pick(k)}
T('Done: '+M+' cards'+(E?' ('+E+' empty)':'')+', '+n+' new offers added'+(x?', '+x+' failed':'')+'. Refresh to check')
}catch(e){J('end '+e);T(e+'. '+n+' added. Tap for report')}
on=G=0})()
