const fs=require('node:fs'), assert=require('node:assert/strict'),{JSDOM,VirtualConsole}=require('jsdom');
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const data=JSON.parse(fs.readFileSync(__dirname+'/comparison.json','utf8'));
const errs=[],v=new VirtualConsole();v.on('jsdomError',err=>errs.push(err.message));
let n=0,count=0;
assert.equal(fs.readFileSync(__dirname+'/v3/index.html','utf8'),html);
const first=new JSDOM(html,{runScripts:'dangerously',url:'https://localhost/',virtualConsole:v}).window;
assert.equal(first.document.documentElement.lang,'en');
assert.match(first.document.querySelector('#brand').textContent,/V3/);
assert.equal(first.document.querySelector('#links a').href,'https://github.com/rockyzl/outpatient-reminder-study/tree/v3.0.0');
first.close();
for(const language of ['zh','en']){
 const w=new JSDOM(html,{runScripts:'dangerously',url:'https://localhost/#'+language,virtualConsole:v}).window;
 const q=sel=>w.document.querySelector(sel),all=sel=>Array.from(w.document.querySelectorAll(sel));
 assert.deepEqual(errs,[]);assert(w.document.documentElement.lang.startsWith(language));
 for(const a of all('#journey a'))assert(q(a.hash));
 assert.equal(all('#journey a').length,4);
 for(const [i,f] of ['longest','rate','recent'].entries()){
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
   for(const key of ['lead','history','boost','recent']){
    const row=q('[data-method="'+key+'"]');
    assert.equal(parseInt(row.querySelector('.hit').textContent),ref[key].hits);
    assert.equal(+row.querySelector('.unseen').textContent,ref[key].unknown);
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
