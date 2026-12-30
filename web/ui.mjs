export const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
export const clamp = x => Math.max(0, Math.min(100, Math.round(Number(x) * 100) || 0));
export const safe = arr => Array.isArray(arr) ? arr : [];
export const label = x => String(x || '').replace(/[_-]/g,' ').replace(/^./,c=>c.toUpperCase());
export const arrow = '<span aria-hidden="true">↗</span>';
export const num = n => String(n).padStart(2,'0');
export function mountain(){
const bands=Array.from({length:21},(_,i)=>{let d='';for(let x=-100;x<=640;x+=4){const y=235-i*5.3 - 125*Math.exp(-(((x-303+i*.6)/84)**2)) - 67*Math.exp(-(((x-445-i*.3)/63)**2)) + 16*Math.sin((x+i*5)/52) + .07*i*(x-340)/10;d+=(x===-100?'M':'L')+x+','+y.toFixed(1)}return '<path d="'+d+'" stroke-opacity="'+(.34+i*.021).toFixed(2)+'"/>'}).join('');
return '<svg class="topo" viewBox="0 0 560 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width=".95">'+bands+'</g><path d="M310 50v-22m0 0 13 4-13 5" fill="none" stroke="#eff5c0"/><circle cx="310" cy="51" r="3" fill="#eff5c0"/></svg>'}
export function empty(icon,title,description){return '<div class="empty"><span aria-hidden="true">'+icon+'</span><div><b>'+esc(title)+'</b><p>'+esc(description)+'</p></div></div>'}
export function head(kicker,heading,sub){return '<div class="pagehead"><div class="kicker"><i></i>'+esc(kicker)+'</div><h1>'+esc(heading)+'</h1><p>'+esc(sub)+'</p></div>'}
export function metric(value,title){return '<div class="metric"><strong>'+esc(value)+'</strong><span>'+esc(title)+'</span></div>'}
export function skillCard(skill,i,all){const attempted=Number(skill.attempts)>0;const pre=safe(skill.prerequisites).map(id=>all.find(s=>s.id===id)?.title||label(id));const pct=clamp(skill.mastery);return '<button class="skill" data-action="skill" data-id="'+esc(skill.id)+'"><span class="sk-top"><span class="sk-number">'+num(i+1)+'</span><span class="circle-arrow" aria-hidden="true">↗</span></span><strong>'+esc(skill.title)+'</strong><span class="sk-description">'+esc(skill.description)+'</span><span class="sk-pre">'+esc(pre.length?'Builds on '+pre.join(', '):'Foundation · No prerequisites')+'</span><span class="meter"><i style="width:'+(attempted?pct:0)+'%"></i></span><span class="sk-bottom">'+(attempted?esc(pct+'% estimated mastery'):'Not practised yet')+'</span></button>'}
export function para(x){if(!x)return '';if(Array.isArray(x))return x.map(para).join('');if(typeof x==='object')return Object.entries(x).map(([k,v])=>'<div class="minikey">'+esc(label(k))+'</div>'+para(v)).join('');return String(x).split(/\n+/).filter(Boolean).map(s=>'<p>'+esc(s)+'</p>').join('')}
