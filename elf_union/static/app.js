const root=document.querySelector('#app'), notice=document.querySelector('#notice')
const items=catalog.items.filter(i=>i.status==='available')
const get=id=>items.find(i=>i.id===id)
const pets=items.filter(i=>i.slot==='companion')
const nameOf=id=>get(id).name.split(' the ')[0]
const key='elf-union-demo-3'
let user, screen, day=3, tab='Christmas', pick, timer
try{user=JSON.parse(localStorage.getItem(key))}catch{}
const fresh=()=>({pet:'otter',coins:110,owned:['starter-scarf','santa-hat','winter-workshop','cosy-room'],neck:'starter-scarf',color:'red',background:'winter-workshop',plan:null})
screen=user?'Home':'Welcome'
user ||= fresh()
function save(){try{localStorage.setItem(key,JSON.stringify(user))}catch{toast('Storage unavailable. Changes last for this session.')}}
function toast(message){notice.textContent=message;clearTimeout(timer);timer=setTimeout(()=>notice.textContent='',2700)}
const paths={
Home:'M3 10 12 3 21 10V21H15V14H9V21H3Z',
Week:'M3 6Q3 5 5 5H19Q21 5 21 7V19Q21 21 19 21H5Q3 21 3 19ZM3 10H21M7 3V7M17 3V7M7 15H10M14 15H17',
Shop:'M4 8H20L21 21H3ZM8 10V6A4 4 0 0 1 16 6V10',
Me:'M16 7A4 4 0 1 1 8 7A4 4 0 1 1 16 7M4 21Q4 14 12 14Q20 14 20 21Z',
Add:'M12 4V20M4 12H20',Wear:'M8 3Q12 9 16 3L22 7 19 12 17 11V21H7V11L5 12 2 7Z',
Moon:'M19 16A9 9 0 0 1 8 4A9 9 0 1 0 19 16Z'}
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[k]}"/></svg>`
const coin='<span class="coin" aria-label="coins">★</span>'
const btn=(action,label,cls='primary',attr='')=>`<button data-do="${action}" class="${cls}" ${attr}>${label}</button>`
const img=src=>`<img alt="" src="assets/${src}">`
function pet(id,gear={},mood='cosy'){
 let layers=img('companions/'+id+'/'+mood+'.png')
 for(const slot of ['body','neck','hat']){
  let item=gear[slot]
  if(item==='starter-scarf')item+='-'+(gear.color||'red')
  if(item)layers+=img('outfits/'+item+'/'+id+'.png')
 }
 return `<span class="pet" role="img" aria-label="${get(id).name}">${layers}</span>`
}
const balanced=()=>`<header>${btn('Home','elf <span>union</span>','logo')}${btn('Shop',coin+' '+user.coins,'balance')}</header>`
const nav=()=>'<nav>'+['Home','Week','Add','Shop','Me'].map(k=>btn(k,icon(k)+(k==='Add'?'':k),k==='Add'?'add':screen===k?'on':'','aria-label="'+(k==='Add'?'Check invite':k)+'"')).join('')+'</nav>'
const dates=['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
function strip(){return '<div class="days">'+dates.map((d,i)=>btn('day:'+i,'<small>'+d+'</small>'+(14+i),i===day?'sel':'')).join('')+'</div>'}
const scene=`<svg class="scene" viewBox="0 0 400 310" preserveAspectRatio="none">
<path fill="#fff9e8" d="M0 212Q70 173 187 233T400 192V310H0Z"/>
<path fill="#e1f5ff" d="M0 259Q100 210 180 242T400 232V310H0Z"/>
<g fill="#367864"><path d="M0 221 41 129 80 228Z M322 218 378 89 432 223Z"/><path fill="#185846" d="M-44 240 3 124 54 238Z M290 238 332 155 380 244Z"/></g>
<path fill="#fffdf5" d="M0 245Q70 235 184 258T400 238V310H0Z"/>
<ellipse cx="200" cy="282" rx="88" ry="9" fill="#e8e1d6"/>
<path d="M0 30Q180 112 400 23" stroke="#194a42" fill="none"/>
${Array.from({length:13},(_,i)=>`<circle cx="${i*32+8}" cy="${75-(i-5.6)**2*1.12}" r="5" fill="${['#ff6448','#ffffed','#ffd737'][i%3]}"/>`).join('')}
${Array.from({length:39},(_,i)=>`<circle cx="${(i*79+i*i*19)%400}" cy="${(i*47+i*i*7)%238}" fill="white" r="${i%3+1}"/>`).join('')}</svg>`
function hero(gear=user){
 const bg=gear.background==='winter-workshop'
 return `<div class="hero" style="${bg?'':'background-image:url(assets/backgrounds/'+gear.background+'.jpg)'}">${bg?scene:''}${pet(gear.pet,gear,user.plan==='late'?'yawning':'cosy')}<span class="bubble">${nameOf(gear.pet)}’s on duty!</span>${screen==='Home'?btn('Wardrobe',icon('Wear'),'','aria-label="Dress up"'):''}</div>`
}
const events=[['10 am · Seminar'],['2 pm · Group project'],['11 am · Tutorial'],['6 pm · CCA'],['5 pm · Work shift'],[],[]]
function agenda(i){
 const list=[...events[i]]
 if(i===3&&user.plan==='late')list.push('10:30 pm · Prata supper')
 if(i===5&&user.plan==='safe')list.push('7 pm · Prata supper')
 return list.map(x=>'<div class="line">'+x+'</div>').join('')||'<p>Nothing planned yet.</p>'
}
function home(){
 const late=user.plan==='late'
 return strip()+'<div class="home">'+hero()+'<div class="sleep"><div class="row"><div><small>'+icon('Moon')+' Tonight’s sleep</small><div class="number">'+(late?'4h 45m':'8h 15m')+'</div></div><small>Goal · 7h</small></div><progress max="540" value="'+(late?285:495)+'"></progress>'+agenda(3)+btn('Add',user.plan?'View supper plan':'Check an invite　→','primary red')+'</div></div>'
}
function tile(i,action,sub){
 const art=i.slot==='background'?'<span class="pet">'+img('backgrounds/'+i.id+'.jpg')+'</span>':i.slot==='companion'?pet(i.id):pet(user.pet,{[i.slot]:i.id})
 return btn(action,art+nameOf(i.id)+'<small>'+sub+'</small>','tile')
}
const grid=(list,fn)=>'<div class="tiles '+(list.length===3?'trio':'')+'">'+list.map(fn).join('')+'</div>'
function selection(){return '<div class="pick"><small>01　/　YOUR COMPANION</small></div><h1>Who’s on your side?</h1><p>Pick a free starter. You can switch anytime.</p>'+grid(pets.filter(i=>i.starter),i=>tile(i,'choose:'+i.id,i.name.split(' the ')[1]))+'<p class="tip">All three friends stay in your collection.</p>'}
const owned=i=>user.owned.includes(i.id)
const level=()=>user.plan==='safe'?3:2
const price=i=>owned(i)?'Owned':i.min_level>level()?'Level '+i.min_level:coin+' '+i.price
function shop(){
 const views={'Christmas':i=>i.slot==='companion'&&i.limited,Friends:i=>i.slot==='companion'&&!i.limited&&!i.starter,Outfits:i=>['neck','hat','body'].includes(i.slot),Rooms:i=>i.slot==='background'}
 return '<div class="banner"><small>1 – 31 DECEMBER 2026</small><h1>Christmas Club</h1>Limited friends, yours to keep.</div><div class="wrap"><div class="tabs">'+Object.keys(views).map(k=>btn('tab:'+k,k,k===tab?'sel':'')).join('')+'</div>'+grid(items.filter(views[tab]),i=>tile(i,'preview:'+i.id,price(i)))+'</div>'
}
const slot=i=>i.slot==='companion'?'pet':i.slot
function preview(){
 const i=get(pick), enough=user.coins>=i.price,locked=i.min_level>level()
 return btn('Shop','← Shop','')+hero({...user,[slot(i)]:i.id})+'<h1>'+i.name+'</h1><p>'+i.description+'</p>'+
 (owned(i)?btn('wear:'+i.id,'Equip'):btn('buy:'+i.id,locked?'Reach level '+i.min_level:enough?'Buy for '+i.price+' coins':'Need '+(i.price-user.coins)+' more coins','primary',locked||!enough?'disabled':''))+
 (!enough&&!owned(i)?btn('Add','Check an invite','secondary'):'')
}
function wardrobe(){
 return '<div class="row"><h1>Dress up</h1>'+btn('Shop','Shop →','')+'</div>'+hero()+
 '<div class="tabs">'+['red','navy','green'].map(c=>btn('scarf:'+c,c+' scarf',user.color===c&&user.neck==='starter-scarf'?'sel':'')).join('')+'</div>'+
 grid(items.filter(i=>owned(i)&&i.slot!=='companion'),i=>tile(i,'wear:'+i.id,user[i.slot]===i.id?i.slot==='background'?'Current':'Take off':i.slot==='background'?'Use room':'Wear'))
}
const sample='Supper after CCA this Thursday at 10:30pm? Prata with JH!'
function week(){
 const summary=dates.map((d,i)=>'<button class="weekday" data-do="day:'+i+'"><b>'+d+' '+(i+14)+'</b><span>'+([...events[i],user.plan==='safe'&&i===5?'7 pm · Prata supper':user.plan==='late'&&i===3?'10:30 pm · Prata supper':''].filter(Boolean).join(' / ')||'Free')+'</span></button>').join('')
 return '<h1>December 2026</h1>'+strip()+'<div class="focus"><h2>'+dates[day]+' '+(day+14)+' Dec</h2>'+agenda(day)+'</div><div class="schedule">'+summary+'</div>'+btn('Add',user.plan?'Open supper plan':'+ Check an invite')
}
function invite(){
 if(user.plan)return result()
 return '<div class="post"><span>✦</span>'+pet(user.pet,user)+'<b>?</b></div><h1>Got plans?</h1><p>Try the sample invite. The AI connection is still in progress.</p><label>Group chat invite<textarea rows="4" id="message">'+sample+'</textarea></label>'+btn('check','Check this invite')+btn('sample','Restore sample','secondary')
}
function verdict(){return '<div class="facing strike"><span class="stamp">UNION ON STRIKE</span>'+pet(user.pet,user,'grumpy')+'<h2>8h 15m → 4h 45m</h2></div><h1>That’s 3½ hours less sleep.</h1><p>With an early lecture on Friday, how about Saturday instead?</p>'+btn('safe','Sat 19 Dec · 7 pm　 +10 coins')+btn('warn','Keep Thursday instead','secondary')}
function result(){
 const safe=user.plan==='safe'
 return '<div class="facing">'+pet(user.pet,user,safe?'cosy':'yawning')+'<h2>'+(safe?'Sleep protected!':'Thursday saved')+'</h2></div><p>Prata supper · '+(safe?'Sat 19 Dec, 7 pm':'Thu 17 Dec, 10:30 pm')+'</p><label>Reply draft<textarea id="reply" rows="3">'+(safe?'Got class early tomorrow. Saturday 7pm can?':'See you Thursday at 10:30!')+'</textarea></label>'+btn('copy','Copy reply','secondary')+btn('Shop','Visit Christmas Club')+btn('Week','View my week','secondary')
}
function profile(){return '<h1>My collection</h1><p>Level '+level()+'　·　'+(level()===3?80:70)+' XP　·　'+pets.filter(owned).length+' / '+pets.length+' friends</p>'+btn('Wardrobe','Dress up '+nameOf(user.pet),'primary red')+grid(pets.filter(owned),i=>tile(i,'choose:'+i.id,user.pet===i.id?'On duty':'Choose'))+btn('Reset','Reset demo','secondary')}
const pages={Home:home,Shop:shop,Choose:selection,Preview:preview,Wardrobe:wardrobe,Me:profile,Add:invite,Strike:verdict,
 Week:week,
 Confirm:()=>'<h1>Did I get that right?</h1><div class="facing">'+pet(user.pet,user)+'<h2>Prata supper</h2>Thu 17 Dec · 10:30 pm – 12:30 am</div>'+btn('Strike','Yes, check my sleep')+btn('Add','Go back','secondary'),
 Warn:()=>'<h1>Keep Thursday?</h1><p>That leaves 4h 45m of estimated sleep, below your 7h goal.</p>'+btn('Strike','See alternatives')+btn('late','Keep it anyway','secondary'),
 Reset:()=>'<h1>Start over?</h1><p>This clears your local demo purchases, plans and outfits.</p>'+btn('restart','Reset demo')+btn('Me','Cancel','secondary')}
function show(next=screen){
 screen=next
 if(screen==='Welcome')root.innerHTML='<div class="intro"><h1>elf union</h1><p>Your little sleep committee.</p>'+pet('otter',{hat:'santa-hat',neck:'starter-scarf'})+btn('Choose','Choose your companion　→')+'<small>Christmas edition · Demo</small></div>'
 else root.innerHTML=(screen==='Choose'?'':balanced())+(['Home','Shop'].includes(screen)?pages[screen]():'<div class="wrap">'+pages[screen]()+'</div>')+(screen==='Choose'?'':nav())
 window.scrollTo(0,0)
}
root.onclick=async e=>{
 const button=e.target.closest('[data-do]')
 if(!button)return
 const [action,id]=button.dataset.do.split(':')
 const item=get(id)
 switch(action){
 case 'choose':
  if(!item.starter&&!owned(item))return
  user.pet=id; user.owned=[...new Set([...user.owned,...pets.filter(i=>i.starter).map(i=>i.id)])];save();day=3;return show('Home')
 case 'day':day=Number(id);return show('Week')
 case 'tab':tab=id;return show('Shop')
 case 'preview':pick=id;return show('Preview')
 case 'buy':
  if(owned(item)||item.price>user.coins||item.min_level>level())return
  user.coins-=item.price;user.owned.push(id);save();show();return toast('Unlocked '+nameOf(id)+'!')
 case 'wear':
  if(!owned(item))return
  const s=slot(item)
  user[s]=screen==='Wardrobe'&&user[s]===id&&!['pet','background'].includes(s)?null:id
  save();return show(screen==='Preview'?'Home':'Wardrobe')
 case 'scarf':user.color=id;user.neck='starter-scarf';save();return show()
 case 'sample':return show('Add')
 case 'check':
  if(document.querySelector('#message').value.trim()!==sample)return toast('Demo mode supports the sample invite only.')
  return show('Confirm')
 case 'warn':return show('Warn')
 case 'safe':case 'late':
  if(!user.plan&&action==='safe'){user.coins+=10;toast('Level 3!  +10 coins')}
  user.plan ||= action;save();day=user.plan==='safe'?5:3;tab='Christmas';return show('Add')
 case 'copy':
  const reply=document.querySelector('#reply')
  try{await navigator.clipboard.writeText(reply.value);toast('Reply copied')}catch{reply.select();toast('Copy the selected reply')}
  return
 case 'restart':user=fresh();try{localStorage.removeItem(key)}catch{};return show('Welcome')
 case 'Home':day=3;return show('Home')
 default:show(action)
 }
}
show()
