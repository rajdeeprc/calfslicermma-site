const $ = id => document.getElementById(id);
const eventURL='https://www.ufc.com/event/ufc-fight-night-january-16-2027';
const stories=[
 ['MAIN EVENT','Rodriguez vs Garcia headlines UFC Dallas','The featherweights meet January 16.','Yair Rodriguez and Steve Garcia headline at American Airlines Center. The main card is scheduled for 7 p.m. Central.',eventURL,'UFC'],
 ['WATCH GUIDE','UFC Dallas start times','Prelims begin at 4 p.m. Central.','The prelims are scheduled for 4 p.m. Central and the main card for 7 p.m. Central on January 16.',eventURL,'UFC']
];
let fights=[];
const last=n=>n.split(' ').at(-1);
const implied=o=>o<0?-o/(100-o):100/(o+100);
const preFight=()=>Date.now()<Date.parse("2027-01-16T22:00:00Z");
const percent=f=>!preFight() || f[3]==null || f[4]==null ? null : Math.round(100*implied(f[3])/(implied(f[3])+implied(f[4])));
const signed=o=>o>0?'+'+o:o;
function modal(html){$('body').innerHTML=html;if(!$('modal').open)$('modal').showModal()}
function selectFight(i){const f=fights[i],p=percent(f);$('market-lines').textContent=p===null?'Pre-fight odds unavailable':last(f[0])+' '+signed(f[3])+' / '+last(f[1])+' '+signed(f[4]);$('market-time').hidden=p===null;$('pick').value=i;$('matchtitle').textContent=last(f[0])+' vs '+last(f[1]);$('pa').textContent=p===null?'Pending':p+'%';$('pb').textContent=p===null?'':100-p+'%';$('bar').parentElement.hidden=p===null;$('bar').style.width=(p??0)+'%';$('na').textContent=last(f[0]);$('nb').textContent=last(f[1])}
function profileHeading(index) {
 const buttons = fights[index].slice(0,2).map((name,side) =>
  '<button class="profile-link" data-profile="'+(index*2+side)+'" aria-label="View profile for '+name+'">'+name+'</button>'
 );
 return '<h2>'+buttons.join(' vs ')+'</h2><small class="profile-hint">Select a fighter to open their UFC profile.</small>';
}
$('body').addEventListener('click',event=>{
 const fighter=event.target.closest('[data-profile]');
 if(fighter){
  const id=Number(fighter.dataset.profile);
  $('body').replaceChildren($('profile-'+id).content.cloneNode(true));
  $('body').querySelector('h2').focus();
  $('body').querySelector('.backmatch').onclick=()=>{
   details(Math.floor(id/2));
   $('body').querySelector('[data-profile="'+id+'"]').focus();
  };
 }
});
function details(i){selectFight(i);const f=fights[i],p=percent(f);if(p===null){modal(profileHeading(i)+'<p>Odds pending. A win estimate requires published prices for both fighters.</p>');return}modal('<span class="eyebrow">'+f[2].toUpperCase()+' · '+f[5].toUpperCase()+'</span>'+profileHeading(i)+'<p><b>'+f[p>=50?0:1]+'</b> has the edge at <b>'+Math.max(p,100-p)+'%</b> in the displayed UFC market snapshot.</p><p>The listed prices are '+signed(f[3])+' for '+last(f[0])+' and '+signed(f[4])+' for '+last(f[1])+'. Converting both to implied probabilities and removing the bookmaker’s margin gives a '+p+'% / '+(100-p)+'% split.</p><a class="source" href="'+eventURL+'" target="_blank" rel="noopener">View official fight card</a>')}
function renderCard(group){const rows=fights.map((f,i)=>({f,i})).filter(({f})=>f[5]===group);$('count').textContent=rows.length+' BOUTS';$('fights').innerHTML=rows.map(({f,i})=>{return '<button class="fight" data-i="'+i+'"><span><span class="boutinfo">'+(i===0?'MAIN EVENT · ':'')+f[2].toUpperCase()+'</span><strong>'+f[0]+' <em>vs</em> '+f[1]+'</strong></span><span class="plus" aria-hidden="true">+</span></button>'}).join('');document.querySelectorAll('[data-tab]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.tab===group))}
$('fights').onclick=e=>{const b=e.target.closest('[data-i]');if(b)details(+b.dataset.i)};
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>renderCard(b.dataset.tab));
$('pick').onchange=e=>selectFight(+e.target.value);
$('breakdown').onclick=()=>details(0);
$('how').onclick=()=>modal('<span class="eyebrow">METHODOLOGY</span><h2>Reading the percentages</h2><p>Calf Slicer MMA uses the two moneyline prices on the UFC event page at the displayed snapshot time. Each price is converted to an implied win probability. Dividing each value by their sum removes the built-in margin so the matchup totals 100%.</p><p>The estimates describe the market at capture time and exclude draws and no contests.</p><a class="source" target="_blank" rel="noopener" href="'+eventURL+'">See source odds</a>');
document.querySelector('.close').onclick=()=>$('modal').close();
$('modal').onclick=e=>{if(e.target===$('modal')&&!e.target.matches(':hover'))$('modal').close()};
$('stories').innerHTML=stories.map((s,i)=>'<button class="story" data-story="'+i+'"><span class="eyebrow">'+s[0]+' · DEC 13</span><strong>'+s[1]+'</strong><p>'+s[2]+'</p></button>').join('');
$('stories').onclick=e=>{const b=e.target.closest('[data-story]');if(!b)return;const s=stories[+b.dataset.story];modal('<span class="eyebrow">'+s[0]+' · DEC 13, 2026</span><h2>'+s[1]+'</h2><p>'+s[3]+'</p><a class="source" href="'+s[4]+'" target="_blank" rel="noopener">Read the source at '+s[5]+'</a>')};
function activeNav(){document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('selected',a.hash===(location.hash||'#fight-center')))}
window.addEventListener('hashchange',activeNav);activeNav();
fetch('card.json').then(r=>r.json()).then(data=>{fights=data;data.forEach((f,i)=>$('pick').add(new Option(last(f[0])+' vs '+last(f[1]),i)));selectFight(0);renderCard('Confirmed bouts')});
