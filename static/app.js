const q=id=>document.getElementById(id);
let session;
function freshSession(){
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), x=>x.toString(16).padStart(2,'0')).join('');
}
function getSession(){
  try{let s=localStorage.getItem('exampledesk-session');if(!/^[a-f0-9]{32}$/.test(s||'')){s=freshSession();localStorage.setItem('exampledesk-session',s)}return s;}
  catch{ return freshSession(); }
}
session=getSession();
const initial=q('messages').innerHTML;
async function request(url,options={}){
  const response=await fetch(url,{...options,headers:{'Content-Type':'application/json','X-Session-ID':session,...options.headers}});
  const body=await response.json();
  if(!response.ok)throw new Error(body.error||'Request failed.');
  return body;
}
function bubble(message){
  q('welcome')?.remove();
  const el=document.createElement('div');el.className='bubble '+message.role;el.textContent=message.text;
  if(message.source){const source=document.createElement('span');source.className='source';source.textContent='SOURCE: '+message.source+' · '+message.title;el.append(source);}
  q('messages').append(el);q('messages').scrollTop=q('messages').scrollHeight;
}
async function analytics(){
  const data=await request('/api/analytics');
  q('total').textContent=data.total;q('rate').textContent=data.match_rate+'%';q('unmatched').textContent=data.unmatched;
  q('bars').replaceChildren();
  if(!data.categories.length){q('bars').textContent='Ask a question to see your topics.';return;}
  for(const x of data.categories){
    const row=document.createElement('div');row.className='bar-row';
    const label=document.createElement('div');label.className='bar-label';
    const left=document.createElement('span'),right=document.createElement('span');
    left.textContent=x.category;right.textContent=x.count;label.append(left,right);
    const bar=document.createElement('progress');bar.max=data.total;bar.value=x.count;bar.setAttribute('aria-label',x.category);
    row.append(label,bar);q('bars').append(row);
  }
}
async function load(){
  q('error').textContent='';
  try{
    const history=await request('/api/history');
    q('messages').innerHTML=initial;
    for(const m of history)bubble(m);
    await analytics();
  }catch(e){q('error').textContent='Could not load data: '+e.message}
}
let busy=false;
async function ask(text){
  if(!text.trim()||busy)return;
  busy=true;q('send').disabled=true;q('reset').disabled=true;q('error').textContent='';
  try{
    const answer=await request('/api/chat',{method:'POST',body:JSON.stringify({message:text})});
    bubble({role:'user',text});bubble(answer);q('message').value='';await analytics();
  }catch(e){q('error').textContent=e.message}
  finally{busy=false;q('send').disabled=false;q('reset').disabled=false;q('message').focus()}
}
q('form').addEventListener('submit',e=>{e.preventDefault();ask(q('message').value);});
q('messages').addEventListener('click',e=>{if(e.target.matches('.prompts button'))ask(e.target.textContent);});
q('reset').addEventListener('click',()=>{session=freshSession();try{localStorage.setItem('exampledesk-session',session)}catch{}load();});
load();
