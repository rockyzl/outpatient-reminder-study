const fs=require('node:fs'), assert=require('node:assert/strict'),{JSDOM,VirtualConsole}=require('jsdom');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const data=JSON.parse(fs.readFileSync(__dirname+'/comparison.json','utf8'));
const errs=[],v=new VirtualConsole();v.on('jsdomError',err=>errs.push(err.message));
let n=0,count=0;
assert.equal(fs.readFileSync(__dirname+'/v3/index.html','utf8'),html);
const first=new JSDOM(html,{runScripts:'dangerously',url:'https://localhost/',virtualConsole:v}).window;
assert.equal(first.document.documentElement.lang,'en');
assert.match(first.document.querySelector('#brand').textContent,/V3/);
assert.equal(first.document.querySelector('#links a').href,'https://github.com/rockyzl/outpatient-reminder-study/tree/v3.1.0');
assert.equal(first.document.querySelector('#winner').dataset.leaders,'history');
assert.equal(first.document.querySelector('.best .rate').textContent,'41.1%');
assert.match(first.document.querySelector('#edge').textContent,/329 of 800.*5 more/);
first.close();
for(const language of ['zh','en']){
 const w=new JSDOM(html,{runScripts:'dangerously',url:'https://localhost/#'+language,virtualConsole:v}).window;
 const q=sel=>w.document.querySelector(sel),all=sel=>Array.from(w.document.querySelectorAll(sel));
 assert.deepEqual(errs,[]);assert(w.document.documentElement.lang.startsWith(language));
 for(const a of all('#journey a'))assert(q(a.hash));
 assert.deepEqual(all('#journey a').map(a=>a.hash),['#test','#example','#calls','#slots']);
 assert.equal(all('h1').length,1);
 assert(q('#result').compareDocumentPosition(q('#rank')) & w.Node.DOCUMENT_POSITION_FOLLOWING);
 assert.equal(q('#rank [aria-pressed=true]').dataset.v,'1');
 assert.equal(all('#rank button').length,4);
 assert(!q('body').textContent.includes('更更新模型'));
 for(const [i,f] of ['longest','rate','boost','recent'].entries()){
   q('#rank [data-v="'+i+'"]').click();
   const scores=data.fiction.map(x=>x[f]);
   assert.equal(all('.slip').indexOf(q('.slip.active')),scores.indexOf(Math.max(...scores)));
 }
 for(const cap of [50,100,200])for(const reserve of [false,true]){
  q('#cap [data-v="'+cap+'"]').click();if(q('#protect').checked!==reserve)q('#protect').click();
  let db=data.capacity[cap], group=reserve?'quota':'free';
  for(let d=-1;d<8;d++){
   q('#day').value=d;q('#day').dispatchEvent(new w.Event('change'));n++;
   const ref=(d<0?db.total:db.daily[d])[group];
   const slots=(d<0?8:1)*cap;
   const order=Object.keys(ref).sort((x,y)=>ref[y].hits-ref[x].hits);
   const leaders=order.filter(key=>ref[key].hits===ref[order[0]].hits);
   assert.deepEqual(all('.barrow').map(e=>e.dataset.method),order);
   assert.deepEqual(all('.best').map(e=>e.dataset.method),leaders);
   assert.equal(q('#winner').dataset.leaders,leaders.join(','));
   assert(q('#headline').textContent.includes(String(cap)));
   assert(q('.scope').textContent.includes(String(cap)));
   assert(q('#edge').textContent.includes(String(ref[order[0]].hits)));
   assert(q('#recap').textContent.includes(q('.best .rate').textContent));
   assert.equal(q('#cap [aria-pressed=true]').dataset.v,String(cap));
   q('#explain').click();
   assert.equal(q('#rank [aria-pressed=true]').textContent,q('.best .method').textContent);
   assert(!/(NaN|undefined|Infinity)/.test(q('main').textContent));
   if(leaders.length>1) assert.match(q('#winner').textContent,/并列|tie/);
   for(const key of ['lead','history','boost','recent']){
    const row=q('[data-method="'+key+'"]');
    assert.equal(parseInt(row.querySelector('.hit').textContent),ref[key].hits);
    assert.equal(+q('.unseen[data-rule="'+key+'"]').textContent,ref[key].unknown);
    assert.equal(row.querySelector('.hit small').textContent,'/ '+slots.toLocaleString('en-US'));
    assert.equal(row.querySelector('.rate').textContent,(ref[key].hits*100/slots).toLocaleString('en-US',{minimumFractionDigits:1, maximumFractionDigits:1})+'%');
    assert(Math.abs(parseFloat(row.querySelector('.track i').style.width) - ref[key].hits*100/slots)<0.001);
   }
   const whole=d<0?db.total:db.daily[d];
   const coverage=q('#daynote .decision').textContent;
   for(const val of [whole.free.history.hits,whole.quota.history.hits,whole.quota.history.unknown])assert(coverage.includes(String(val)));
   const delta=ref.recent.hits-ref.history.hits;assert(q('#daynote').textContent.includes(String(delta)));
   if(d===-1){
    let a=db.daily.map(r=>r[group].recent.hits-r[group].history.hits);
    assert.deepEqual(all('.miniStats .em').map(x=>parseInt(x.textContent)),[a.filter(z=>z>0).length,a.filter(z=>z<0).length,a.filter(z=>z===0).length]);
   }
  }
 }
 const delta=()=>['0','1'].map(i=>+q('#change'+i).textContent.match(/\d+/)[0]);
 assert.deepEqual(delta(),[2,15]);assert.match(q('#diff').textContent,/B.*13/);
 q('#same').click();assert.deepEqual(delta(),[12,7]);assert.match(q('#diff').textContent,/A.*5/);
 for(const [i,value] of [[1,23],[0,75],[1,75]]){let x=q('#after'+i);x.value=value;x.dispatchEvent(new w.Event('input'));assert.equal(q('#out'+i).textContent,value+'%')}
 assert.match(q('#diff').textContent,/两组都不会|neither group/);
 q('#initial').click();assert.deepEqual(delta(),[2,15]);
 for(let j=0;j<16;j++){
  const a=[1,2,4,8].map(i=>Boolean(i&j));
  for(let i=0;i<4;i++)if(q('#av'+i).checked!==a[i])q('#av'+i).click();
  const best=a[0]&&a[3]||a[1]&&a[2]?2:a.some(Boolean)?1:0;
  const pairs=w.schedules(a);
  for(const [k,pair] of pairs.entries()){
   const used=pair.filter(z=>z>=0);
   assert.equal(used.length,new Set(used).size);pair.forEach((p,s)=>assert(p===-1||a[2*p+s]));
   assert.equal(used.length,parseInt(all('#assign strong')[k].textContent));
  }
  assert.equal(+all('#assign strong')[1].textContent[0],best);count++;
 }
 q('#resetSlots').click();assert.deepEqual(all('#assign strong').map(e=>+e.textContent[0]),[1,2]);
 q('#lang').click();assert(!w.document.documentElement.lang.startsWith(language));assert.equal(q('#day').value,'7');assert(q('#protect').checked);
 assert.deepEqual(errs,[]);w.close()
}
console.log('PASS',n,'replay cases,',count,'availability cases, both language toggles, fictional rankings and call scenarios.');
