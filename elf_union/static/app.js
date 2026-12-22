const root=document.querySelector('#app'), notice=document.querySelector('#notice')
const badgeNames={'first-strike-averted':'First Strike Averted','nice-list':'Nice List','big-spender':'Big Spender','dressed-up':'Dressed Up'}
let items=[], user=null, screen='Loading', day=0, tab='Christmas', pick=null, timer=null, weekTimer=null
let weekData=[], dailyData=null, currentInvite=null, currentCheck=null, accepted=null, fixMode=false
const get=id=>items.find(i=>i.id===id)
const pets=()=>items.filter(i=>i.slot==='companion')
const nameOf=id=>get(id)?.name?.split(' the ')[0]||'Pip'
const esc=value=>String(value??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
function syncProfile(p){user={...p,pet:p.companion,color:p.scarf_colour||'red',background:p.equipped?.background,hat:p.equipped?.hat,body:p.equipped?.body,neck:p.equipped?.neck}}
function toast(message){notice.textContent=message;clearTimeout(timer);timer=setTimeout(()=>notice.textContent='',3200)}
async function refreshWeek(redraw=false){const r=await elfApi.get('week');weekData=r.days;if(redraw&&screen==='Week')show('Week')}
async function refreshShop(){const r=await elfApi.get('shop');items=r.items;shopData=r;syncProfile(r.profile)}
let shopData=null
async function refreshProfile(){const r=await elfApi.get('profile');syncProfile(r.profile)}
async function refreshDaily(){dailyData=await elfApi.post('review')}
const paths={
Home:'M3 10 12 3 21 10V21H15V14H9V21H3Z',
Week:'M3 6Q3 5 5 5H19Q21 5 21 7V19Q21 21 19 21H5Q3 21 3 19ZM3 10H21M7 3V7M17 3V7M7 15H10M14 15H17',
Shop:'M4 8H20L21 21H3ZM8 10V6A4 4 0 0 1 16 6V10',
Me:'M16 7A4 4 0 1 1 8 7A4 4 0 1 1 16 7M4 21Q4 14 12 14Q20 14 20 21Z',
Add:'M12 4V20M4 12H20',Wear:'M8 3Q12 9 16 3L22 7 19 12 17 11V21H7V11L5 12 2 7Z',
Moon:'M19 16A9 9 0 0 1 8 4A9 9 0 1 0 19 16Z'}
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[k]}"/></svg>`
function dailyMark(mark){const marks={ok:['mark-ok','Looks good','M6 14l4.5 4.5L22 7'],bad:['mark-bad','Needs attention','M7 7l14 14M21 7L7 21'],warn:['mark-warn','Heads up','M14 4L25 23H3L14 4ZM14 10v5M14 19v.2']};const [kind,label,path]=marks[mark]||marks.warn;return `<span class="daily-mark ${kind}" role="img" aria-label="${label}"><svg viewBox="0 0 28 28" aria-hidden="true"><path d="${path}"/></svg></span>`}
const coin='<span class="coin" aria-label="coins">★</span>'
const btn=(action,label,cls='primary',attr='')=>`<button data-do="${action}" class="${cls}" ${attr}>${label}</button>`
const img=src=>src?`<img alt="" src="${esc(src.startsWith('/')?src:'/static/'+src)}">`:'<span class="pet-empty">&#x2728;</span>'
function pet(id,gear={},mood='cosy'){
 const animal=get(id)
 let layers=img(`/static/assets/companions/${id}/${mood}.png`)
 for(const slot of ['body','neck','hat']){
  let item=gear[slot]
  if(item==='starter-scarf')item+='-'+(gear.color||'red')
  if(item)layers+=img(`/static/assets/outfits/${item}/${id}.png`)
 }
 return `<span class="pet" role="img" aria-label="${esc(nameOf(id))}">${layers}</span>`
}
const balanced=()=>`<header>${btn('Home','elf <span>union</span>','logo')}${btn('Shop',coin+' '+user.coins,'balance')}</header>`
const nav=()=>'<nav>'+['Home','Week','Add','Shop','Me'].map(k=>btn(k,icon(k)+(k==='Add'?'':k),k==='Add'?'add':screen===k?'on':'','aria-label="'+(k==='Add'?'Check invite':k)+'"')).join('')+'</nav>'
const dates=['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
const scene=`<svg class="scene" viewBox="0 0 400 310" preserveAspectRatio="none">
<path fill="#fff9e8" d="M0 212Q70 173 187 233T400 192V310H0Z"/>
<path fill="#e1f5ff" d="M0 259Q100 210 180 242T400 232V310H0Z"/>
<g fill="#367864"><path d="M0 221 41 129 80 228Z M322 218 378 89 432 223Z"/><path fill="#185846" d="M-44 240 3 124 54 238Z M290 238 332 155 380 244Z"/></g>
<path fill="#fffdf5" d="M0 245Q70 235 184 258T400 238V310H0Z"/>
<ellipse cx="200" cy="282" rx="88" ry="9" fill="#e8e1d6"/>
<path d="M0 30Q180 112 400 23" stroke="#194a42" fill="none"/>
${Array.from({length:13},(_,i)=>`<circle cx="${i*32+8}" cy="${75-(i-5.6)**2*1.12}" r="5" fill="${['#ff6448','#ffffed','#ffd737'][i%3]}"/>`).join('')}
${Array.from({length:39},(_,i)=>`<circle cx="${(i*79+i*i*19)%400}" cy="${(i*47+i*i*7)%238}" fill="white" r="${i%3+1}"/>`).join('')}</svg>`
function hero(gear=user,mood=user?.mood||'cosy'){
 const bg=gear?.background==='winter-workshop'
 const display=nameOf(gear?.pet||'otter')
 return `<div class="hero" style="${bg?'':'background-image:url(/static/assets/backgrounds/'+esc(gear?.background||'cosy-room')+'.jpg)'}">${bg?scene:''}${pet(gear?.pet||'otter',gear,mood)}<span class="bubble">${display}&#8217;s on duty!</span>${screen==='Home'?btn('Wardrobe',icon('Wear'),'','aria-label="Dress up"'):''}</div>`
}
function strip(){return '<div class="days">'+weekData.map((d,i)=>btn('day:'+i,'<small>'+esc(d.label)+'</small>'+esc(new Date(d.date+'T12:00:00').getDate()),i===day?'sel':'')).join('')+'</div>'}
function timeLabel(value){const parts=new Intl.DateTimeFormat('en-SG',{hour:'numeric',minute:'2-digit',hour12:true}).formatToParts(new Date(value));const part=type=>parts.find(item=>item.type===type)?.value||'';return `${part('hour')}${part('minute')==='00'?'':`:${part('minute')}`}${part('dayPeriod').toLowerCase()}`}
function dateLabel(value){return new Intl.DateTimeFormat('en-SG',{weekday:'short',day:'numeric',month:'short'}).format(new Date(value+'T12:00:00'))}
function eventLine(event){return `<div class="line"><time>${esc(timeLabel(event.start))}</time><span>${esc(event.title||event.category)}</span>${event.source==='telegram'?'<small class="source-tag">via Telegram</small>':''}</div>`}
function agenda(index){const entry=weekData[index];return entry?.events?.length?entry.events.map(eventLine).join(''):'<p>Nothing planned yet.</p>'}
function home(){
 const today=weekData[0], check=dailyData
 return strip()+'<div class="home">'+hero()+'<div class="sleep"><div class="row"><div><small>'+icon('Moon')+' Tonight&#8217;s sleep</small><div class="number">'+esc(today?.sleep_label||'&mdash;')+'</div></div><small>Goal &middot; sleep floor</small></div><progress max="1" value="'+Number(today?.fuel||0)+'"></progress>'+agenda(0)+btn('Add','Check an invite &nbsp;&rarr;','primary red')+'</div></div>'+dailyCard(check)
}
function dailyCard(data){if(!data)return '';return `<section class="wrap daily"><h2>Tomorrow&#8217;s check &middot; ${esc(data.day_label)}</h2><b>${esc(data.score)} &middot; ${esc(data.label)}</b>${data.lines.map(line=>`<div class="line">${dailyMark(line.mark)}<span>${esc(line.text)}</span></div>`).join('')}<p><b>${esc(nameOf(user.pet))}&#8217;s tip:</b> ${esc(data.tip)}</p></section>`}
function tile(i,action,sub){
 const art=i.slot==='background'?img(i.art?.still):i.slot==='companion'?pet(i.id):pet(user.pet,{[i.slot]:i.id,color:user.color})
 return btn(action,art+esc(nameOf(i.id))+'<small>'+sub+'</small>','tile')
}
const grid=(list,fn)=>'<div class="tiles '+(list.length===3?'trio':'')+'">'+list.map(fn).join('')+'</div>'
function selection(){const available=pets().filter(i=>user.owned.includes(i.id)&&i.price===0);return '<div class="pick"><small>01&nbsp;/&nbsp;YOUR COMPANION</small></div><h1>Who&#8217;s on your side?</h1><p>Pick a free starter. You can switch anytime.</p>'+grid(available,i=>tile(i,'choose:'+i.id,i.name.split(' the ')[1]||i.name))+'<p class="tip">Your companion can change anytime.</p>'}
const owned=i=>Boolean(i&&user.owned.includes(i.id))
const level=()=>user.level
const price=i=>({owned:'Owned',equipped:'Equipped',claimable:'Claim free',need_coins:`Need ${esc(i.coins_needed)} more`,locked_level:`Level ${esc(i.min_level)}`,coming_soon:'Coming soon',buyable:coin+' '+esc(i.price)}[i.state]||esc(i.state))
function shop(){
 const views={'Christmas':i=>i.season==='christmas-2026'&&i.slot==='companion',Friends:i=>i.season==='always'&&i.slot==='companion'&&i.price>0,Outfits:i=>['neck','hat','body'].includes(i.slot),Rooms:i=>i.slot==='background'}
 const season=shopData?.seasons?.find(s=>s.id==='christmas-2026')
 return '<div class="banner"><small>'+esc(season?.banner||'Christmas Collection 2026')+'</small><h1>Christmas Club</h1>'+esc(season?.days_left===undefined?'Limited friends, yours to keep.':`Leaves in ${season.days_left} days` )+'</div><div class="wrap"><div class="tabs">'+Object.keys(views).map(k=>btn('tab:'+k,k,k===tab?'sel':'')).join('')+'</div>'+grid(items.filter(views[tab]),i=>tile(i,'preview:'+i.id,price(i)))+'</div>'
}
const slot=i=>i.slot==='companion'?'pet':i.slot
function preview(){const i=get(pick);if(!i)return '<h1>Item unavailable</h1>';const gear={...user,[slot(i)]:i.id};const state=i.state;const action=state==='claimable'?'claim':state==='buyable'?'buy':'wear';return btn('Shop','&larr; Shop','')+hero(gear)+`<h1>${esc(i.name)}</h1><p>${esc(i.description||'')}</p>`+(state==='owned'||state==='equipped'?btn('wear:'+i.id,'Equip'):btn(action+':'+i.id,state==='need_coins'?`Need ${i.coins_needed} more coins`:state==='locked_level'?`Reach level ${i.min_level}`:state==='coming_soon'?'Coming soon':`Buy for ${i.price} coins`,'primary',state==='need_coins'||state==='locked_level'||state==='coming_soon'?'disabled':''))}
function wardrobe(){return '<div class="row"><h1>Dress up</h1>'+btn('Shop','Shop &rarr;','')+'</div>'+hero()+'<div class="tabs">'+['red','navy','green'].map(c=>btn('scarf:'+c,c+' scarf',user.color===c&&user.neck==='starter-scarf'?'sel':'')).join('')+'</div>'+grid(items.filter(i=>owned(i)&&i.slot!=='companion'),i=>tile(i,'wear:'+i.id,user.equipped?.[i.slot]===i.id?'Current':'Wear'))}
function week(){const selected=weekData[day]||weekData[0];return `<h1>My week</h1>${btn('Calendar','Import calendar','secondary import-link')}${strip()}<section class="focus"><div class="focus-heading"><h2>${esc(selected?dateLabel(selected.date):'')}</h2><span class="sleep-tag">${esc(selected?.sleep_label||'')}</span></div><div class="focus-events">${agenda(day)}</div></section><div class="schedule">${weekData.map((d,i)=>`<button class="weekday" data-do="day:${i}"><b>${esc(d.label)} ${new Date(d.date+'T12:00:00').getDate()}</b><span class="week-events">${d.events.length?d.events.map(e=>`<span class="event-chip">${esc(e.title||e.category)}${e.source==='telegram'?'<small class="source-tag">via Telegram</small>':''}</span>`).join(''):'<span class="event-chip free-chip">Free</span>'}</span><small class="weekday-sleep">${esc(d.sleep_label)}</small></button>`).join('')}</div>`}
function calendarPage(){
 return `<h1>Import calendar</h1>
 <p>Bring your Google Calendar into My week.</p>
 <section class="calendar-box">
 <b>Next 14 days &middot; Singapore time</b>
 <p>Export your calendar on a computer and unzip the download. Choose one calendar file below.</p>
 <label for="ics">Calendar file (.ics)</label>
 <input id="ics" type="file" accept=".ics,text/calendar">
 <div id="feedback" role="status"></div>
 ${btn('upload','Import calendar')}
 </section>
 <p>This is a one-time import. Duplicates are skipped. Changes and cancellations won’t remove older entries.</p>
 ${btn('Week','Back to my week','secondary')}`
}
async function uploadCalendar(button){
 const input=document.querySelector('#ics'), status=document.querySelector('#feedback')
 const file=input.files[0]
 if(!file || !file.name.toLowerCase().endsWith('.ics')){
  status.textContent='Choose an .ics file. If you have a ZIP, unzip it first.'
  return
 }
 button.disabled=input.disabled=true
 status.textContent='Reading calendar…'
 let saved=false
 try{
  const text=(await file.text()).trim()
  if(!text.toUpperCase().startsWith('BEGIN:VCALENDAR'))throw new Error('Choose a valid iCalendar export.')
  const result=await elfApi.post('calendar/import',{ics_text:text})
  saved=true
  dailyData=null
  await Promise.all([refreshWeek(),refreshProfile()])
  if(input.isConnected){day=0;show('Week')}
  toast(result.imported+' added · '+result.skipped_duplicates+' duplicates skipped · Next 14 days')
  refreshDaily().then(()=>{if(screen==='Home')show('Home')}).catch(reportError)
 }catch(error){
  const message=saved?'Import saved. Refresh to reload your week.':error.message
  if(input.isConnected)status.textContent=message
  else toast(message)
 }finally{button.disabled=input.disabled=false}
}
function invite(){return '<div class="post"><span>&#x2726;</span>'+pet(user.pet,user)+'<b>?</b></div><h1>Got plans?</h1><p>Tell '+esc(nameOf(user.pet))+' what&#8217;s happening and check its effect on your sleep.</p><label>Group chat invite<textarea rows="4" id="message" placeholder="e.g. Dinner with friends on Friday at 7 pm"></textarea></label>'+btn('check','Check this invite')}
function localInput(iso){if(!iso)return '';const d=new Date(iso);const z=n=>String(n).padStart(2,'0');return `${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())}T${z(d.getHours())}:${z(d.getMinutes())}`}
function sgIso(value){if(!value)return null;return `${value}:00+08:00`}
function confirmPage(){if(!currentInvite)return '';return '<h1>Did '+esc(nameOf(user.pet))+' get that right?</h1><div class="focus"><h2>'+esc(currentInvite.summary_for_confirm||currentInvite.title)+'</h2></div>'+(fixMode?'<label>Title<input id="edit-title" value="'+esc(currentInvite.title||currentInvite.category)+'"></label><label>Date and start<input id="edit-start" type="datetime-local" value="'+localInput(currentInvite.start)+'"></label><label>End<input id="edit-end" type="datetime-local" value="'+localInput(currentInvite.end)+'"></label><label>Place<input id="edit-place" value="'+esc(currentInvite.location_label||'')+'"></label>'+btn('looks','Check my sleep')+btn('fix','Cancel edits','secondary'):btn('looks','Looks right &mdash; check my sleep')+btn('fix','Fix details','secondary'))}
function verdict(){if(!currentCheck)return '';const strike=['strike','already_short'].includes(currentCheck.state);const mood=currentCheck.mood||'cosy';const before=currentCheck.sleep_before_label||'';const after=currentCheck.sleep_after_label||'';const slots=(currentCheck.slots||[]).map(s=>btn('accept:'+s.id,esc(s.label)+' &middot; +'+esc(s.reward_coins)+' coins')).join('');const companion=esc(nameOf(user.pet));return `<div class="facing ${strike?'strike':''}">${strike?'<span class="stamp">UNION ON STRIKE</span>':''}${pet(user.pet,user,mood)}<h2>${esc(before)} &rarr; ${esc(after)}</h2></div><h1>${strike?companion+' found a safer time.':'Sleep protected!'}</h1><p><b>${companion} says:</b> ${esc((currentCheck.companion_line||'').replace(/^\s*Pip says:?\s*/i,''))}</p>${slots}${currentCheck.draft_reply?'<label>Reply draft<textarea id="reply" rows="3">'+esc(currentCheck.draft_reply)+'</textarea></label>'+btn('copy','Copy reply','secondary'):''}${btn('accept:original',strike?'Keep original anyway':'Accept original time','secondary')}`}
function askPage(){return '<div class="post"><span>&#x2726;</span>'+pet(user.pet,user)+'</div><h1>Quick question</h1><p>'+esc(currentCheck?.question||`What detail should ${nameOf(user.pet)} know?`)+'</p>'}
function result(){if(!accepted)return '';const reward=accepted.reward||{};const event=accepted.event||{};const date=event.start?new Date(event.start):null;const slot=currentCheck?.slots?.find(s=>s.id===acceptedChoice);const label=slot?.label||(date?`${new Intl.DateTimeFormat('en-SG',{weekday:'short'}).format(date)} ${new Intl.DateTimeFormat('en-SG',{hour:'numeric',minute:'2-digit'}).format(date)}`:'Added to your week');return `<div class="facing ${reward.level_up?'confetti':''}">${pet(user.pet,user,user.mood)}<h2>${reward.level_up?'Level up! Level '+reward.new_level:'Sleep protected!'}</h2></div><h1>${esc(label)}</h1><p>+${esc(reward.coins_awarded||0)} coins &middot; ${esc(user.coins)} total</p>${reward.badge?'<p>&#x1f3c5; '+esc(reward.badge)+'</p>':''}${accepted.gcal_link?`<a class="primary" href="${esc(accepted.gcal_link)}" target="_blank" rel="noopener">Add to Google Calendar</a>`:''}${currentCheck?.draft_reply?'<label>Reply draft<textarea id="reply" rows="3">'+esc(currentCheck.draft_reply)+'</textarea></label>'+btn('copy','Copy reply','secondary'):''}${btn('Week','View my week','secondary')}`}
function profilePage(){const friends=pets().filter(owned);return '<h1>My collection</h1><p>Level '+esc(user.level)+' &middot; '+esc(user.xp)+' XP &middot; '+friends.length+' / '+pets().length+' friends</p>'+btn('Wardrobe','Dress up '+esc(nameOf(user.pet)),'primary red')+grid(friends,i=>tile(i,'choose:'+i.id,user.pet===i.id?'On duty':'Choose'))+btn('Calendar','Import calendar','secondary')+btn('Reset','Reset demo','secondary')}
const pages={Calendar:calendarPage,Home:home,Shop:shop,Choose:selection,Preview:preview,Wardrobe:wardrobe,Me:profilePage,Add:invite,Confirm:confirmPage,Strike:verdict,Ask:askPage,Result:result,Week:week,Welcome:()=>'<div class="intro"><h1>elf union</h1><p>Your little sleep committee.</p>'+pet(user?.pet||'otter',{hat:'santa-hat',neck:'starter-scarf'})+btn('Choose','Choose your companion ?')+'<small>Christmas edition ? Demo</small></div>',Reset:()=>'<h1>Start over?</h1><p>This resets the live demo profile and week.</p>'+btn('restart','Reset demo')+btn('Me','Cancel','secondary')}
function show(next=screen){
 screen=next
 if(weekTimer){clearInterval(weekTimer);weekTimer=null}
 if(!user&&screen!=='Loading'&&screen!=='Offline')screen='Offline'
 const noChrome=['Welcome','Choose','Loading','Offline'].includes(screen)
 root.innerHTML=screen==='Loading'?`<div class="wrap"><h1>Waking ${esc(nameOf(user?.pet))}&hellip;</h1></div>`:screen==='Offline'?`<div class="wrap"><h1>Workshop unavailable</h1><p>Refresh to reconnect to ${esc(nameOf(user?.pet))} and your live demo.</p></div>`:(noChrome?'':balanced())+(screen==='Welcome'?pages.Welcome():screen==='Choose'?'<div class="wrap">'+pages.Choose()+'</div>':(['Home','Shop'].includes(screen)?pages[screen]():'<div class="wrap">'+(pages[screen]?.()||'')+'</div>'))+(noChrome?'':nav())
 window.scrollTo(0,0)
 if(screen==='Week')weekTimer=setInterval(()=>refreshWeek(true).catch(reportError),5000)
}
let errorToastShown=false
function reportError(error){if(errorToastShown)return;errorToastShown=true;toast(error?.message||`${nameOf(user?.pet)} could not reach the Workshop. Please try again.`)}
async function refreshAfterAction(){await Promise.all([refreshProfile(),refreshShop(),refreshWeek()])}
async function checkInvite(){
 let invite={...currentInvite}
 if(fixMode){
  invite.title=document.querySelector('#edit-title').value.trim()||invite.category
  invite.location_label=document.querySelector('#edit-place').value.trim()
  const start=document.querySelector('#edit-start').value,end=document.querySelector('#edit-end').value
  if(start)invite.start=sgIso(start)
  if(end)invite.end=sgIso(end)
 }
 currentCheck=await elfApi.post('check',{invite})
 fixMode=false
 show(currentCheck.action==='ask'?'Ask':'Strike')
}
async function acceptChoice(choice){
 acceptedChoice=choice
 accepted=await elfApi.post('accept',{check_id:currentCheck.check_id,choice})
 syncProfile(accepted.profile)
 await Promise.all([refreshShop(),refreshWeek()])
 show('Result')
}
let acceptedChoice='original'
async function boot(){
 show('Loading')
 try{
  const p=await elfApi.get('profile');syncProfile(p.profile)
  await refreshShop()
  await refreshWeek()
  await refreshDaily()
  await refreshProfile()
  errorToastShown=false
  show(user.pet?'Home':'Welcome')
 }catch(error){show('Offline');reportError(error)}
}
root.onclick=async e=>{
 const button=e.target.closest('[data-do]');if(!button)return
 const [action,...parts]=button.dataset.do.split(':');const id=parts.join(':');const item=get(id)
 try{
  if(action==='upload'){await uploadCalendar(button);return}
  if(action==='Home'){show('Home');return}
  if(action==='Week'){day=0;await refreshWeek();show('Week');return}
  if(action==='Add'){currentInvite=null;currentCheck=null;fixMode=false;show('Add');return}
  if(action==='Shop'){await refreshShop();tab='Christmas';show('Shop');return}
  if(action==='Me'){show('Me');return}
  if(action==='Choose'){show('Choose');return}
  if(action==='day'){day=Number(id);show('Week');return}
  if(action==='tab'){tab=id;show('Shop');return}
  if(action==='preview'){pick=id;show('Preview');return}
  if(action==='choose'){
   const r=await elfApi.post('profile/animal',{companion:id,scarf_colour:user.color||'red'});syncProfile(r.profile);await refreshShop();show('Home');return
  }
  if(action==='scarf'){
   const r=await elfApi.post('profile/animal',{companion:user.pet,scarf_colour:id});syncProfile(r.profile);await refreshShop();show('Wardrobe');return
  }
  if(action==='buy'||action==='claim'){
   const r=await elfApi.post('shop/'+action,{item_id:id});syncProfile(r.profile);await refreshShop();show('Shop');toast('Unlocked '+nameOf(id)+'!');return
  }
  if(action==='wear'){
   if(!item)return
   if(item.slot==='companion'){const r=await elfApi.post('profile/animal',{companion:id,scarf_colour:user.color||'red'});syncProfile(r.profile)}
   else{const r=await elfApi.post('shop/equip',{item_id:id});syncProfile(r.profile)}
   await refreshShop();show(screen==='Preview'?'Home':'Wardrobe');return
  }
  if(action==='check'){
   const text=document.querySelector('#message').value.trim();if(!text){toast('Add the invite text first.');return}
   const r=await elfApi.post('understand',{text});currentInvite=r.invite;fixMode=false;show('Confirm');return
  }
  if(action==='fix'){fixMode=!fixMode;show('Confirm');return}
  if(action==='looks'){await checkInvite();return}
  if(action==='accept'){await acceptChoice(id||'original');return}
  if(action==='warn'){await acceptChoice('original');return}
  if(action==='apply-fix'){toast('No move is available in this check.');return}
  if(action==='copy'){
   const reply=document.querySelector('#reply');try{await navigator.clipboard.writeText(reply.value);toast('Reply copied')}catch{reply.select();toast('Copy the selected reply')}return
  }
  if(action==='Reset'){show('Reset');return}
  if(action==='restart'){
   const r=await elfApi.post('demo/reset');syncProfile(r.profile);currentInvite=null;currentCheck=null;accepted=null;day=0
   await Promise.all([refreshShop(),refreshWeek(),refreshDaily(),refreshProfile()]);show(user.pet?'Home':'Welcome');return
  }
  show(action)
 }catch(error){reportError(error)}
}
boot()
