/* SkillPath career fieldguide. The server is authoritative for every turn. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const key = 'skillpath.fieldguide.v3';
  const allText = value => Array.isArray(value) ? value.filter(x => typeof x === 'string' && x.trim()) : [];
  const txt = value => typeof value === 'string' ? value : '';
  const num = value => Number.isFinite(value) && value > 0 ? value : null;
  const element = (tag, cls = '', value = null) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (value !== null) node.textContent = String(value);
    return node;
  };
  const button = (label, cls, handler) => {
    const b = element('button', cls, label); b.type = 'button'; b.addEventListener('click', handler); return b;
  };
  const emptyState = () => ({history: [], checks: [], draft: '', questions: []});
  let storeOK = true, discarded = false;
  const read = () => {
    let raw;
    try { raw = localStorage.getItem(key); } catch (_) { storeOK = false; return emptyState(); }
    if (!raw) return emptyState();
    try {
      const data = JSON.parse(raw);
      if (data.version !== 1 || !Array.isArray(data.history) || data.history.length > 20 ||
          data.history.some(x => typeof x !== 'string' || !x.trim() || x.length > 400)) throw Error();
      return {history: data.history.slice(), checks: allText(data.checks).filter(k => /^stage:[\w-]{1,100}$|^test:\d{1,2}$/.test(k)).slice(0,48), draft: txt(data.draft).slice(0,400), questions:Array.isArray(data.questions)?data.questions.slice(0,data.history.length+1).map(q=>typeof q==='string'&&q.length<=220?q:null):[]};
    } catch (_) {
      discarded = true; try { localStorage.removeItem(key); } catch (_) { storeOK = false; } return emptyState();
    }
  };
  let saved = read(), current = null, aiFallback = false, busy = false, assistBusy = false, assistToken = 0, seq = 0, optIn = false, expanded = false;
  const FIELD_BATCH = 12;
  let fieldItems = [], activeGroup = '', fieldLimit = FIELD_BATCH;
  function persist() {
    try {
      if (!saved.history.length && !saved.checks.length && !saved.draft) localStorage.removeItem(key);
      else localStorage.setItem(key, JSON.stringify({...saved, version: 1}));
    } catch (_) { storeOK = false; }
    $('save-state').textContent = !storeOK ? 'Storage is unavailable. Download your plan before closing.' :
      discarded ? 'An unreadable saved path was cleared. Start a fresh conversation.' :
      saved.history.length || saved.draft ? 'Your answers stay here when you return.' : 'Your route is saved on this device.';
  }
  const phaseNames = {interest:'The starting point',focus:'Choose a focus',experience:'Your starting level',goal:'Your destination',project:'Choose a project',time:'Your weekly rhythm',clarify:'A closer look'};
  const expNames = {new:'Starting from scratch',some:'Tried the basics',built:'Built independently'};
  const goalNames = {explore:'Explore the field',job:'Prepare for a first job',product:'Build a useful product',switch:'Switch careers'};
  const domains = new Set(["cheatsheetseries.owasp.org", "content.naic.org", "design-system.service.gov.uk", "developer.android.com", "developer.mozilla.org", "docs.blender.org", "docs.celeryq.dev", "docs.docker.com", "docs.flutter.dev", "docs.langchain.com", "duckdb.org", "fastapi.tiangolo.com", "fdc.nal.usda.gov", "huggingface.co", "learnenglish.britishcouncil.org", "medlineplus.gov", "openai.github.io", "openstax.org", "opentelemetry.io", "phet.colorado.edu", "sbert.net", "science.nasa.gov", "scikit-learn.org", "web.dev", "www.acs.org", "www.aia.org", "www.asce.org", "www.asm.org", "www.asme.org", "www.bgci.org", "www.bls.gov", "www.cdc.gov", "www.consumerfinance.gov", "www.epa.gov", "www.fao.org", "www.fda.gov", "www.genome.gov", "www.gov.uk", "www.iise.org", "www.investor.gov", "www.nasa.gov", "www.nibib.nih.gov", "www.nidcr.nih.gov", "www.nist.gov", "www.oecd.org", "www.open.edu", "www.opm.gov", "www.planning.org", "www.pmi.org", "www.postgresql.org", "www.psscive.ac.in", "www.theiia.org", "www.unesco.org", "www.usgs.gov", "www.who.int", "www.woah.org"]);
  function safeURL(v) {
    try { const u = new URL(v); return u.protocol === 'https:' && !u.username && !u.password && !u.port && domains.has(u.hostname) ? u.href : null; } catch (_) { return null; }
  }
  const say = text => { $('announce').textContent = text; };
  function refreshControls() {
    const open = Boolean(current && !current.done) && !busy && !assistBusy && saved.history.length < 20;
    $('answer').readOnly = !open; $('submit-answer').disabled = !open || !$('answer').value.trim();
    $('submit-answer').firstChild.nodeValue = busy && current ? 'Thinking… ' : 'Send reply ';
    $('interpret').disabled = !open || !optIn || !$('answer').value.trim();
    $('ai-followup').disabled = !open || !optIn || !$('answer').value.trim();
    $('back').disabled = busy || assistBusy || !saved.history.length;
    $('reset').disabled = busy || assistBusy;
    $('suggestion-wrap').querySelectorAll('button').forEach(b => { b.disabled = !open; });
    $('field-query').readOnly = !open;
    $('assist-wrap').hidden = !optIn || !current || current.done;
    $('conversation-area').setAttribute('aria-busy', String(busy));
  }
  function clearAssist() {
    assistToken++; assistBusy = false; $('match').replaceChildren(); $('assist').open = false;
  }
  async function http(path, body, timeout = 12000) {
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), timeout);
    try {
      const response = await fetch(path, {method:body === undefined ? 'GET' : 'POST',credentials:'same-origin',cache:'no-store',headers:body === undefined ? {Accept:'application/json'} : {'Content-Type':'application/json',Accept:'application/json'},body:body === undefined ? undefined : JSON.stringify(body),signal:controller.signal});
      if (!response.ok) { const e = Error(); e.status = response.status; throw e; }
      return await response.json();
    } finally { clearTimeout(timer); }
  }
  function notes(ctx, done) {
    const rows = [['Field',txt(ctx.domain_title),'Still exploring'],['Focus',txt(ctx.track_title),'Not chosen yet'],
      ['Starting level',expNames[ctx.experience] || txt(ctx.experience)],['Goal',goalNames[ctx.goal] || txt(ctx.goal)],
      ['Project',txt(ctx.project_title)],['Weekly rhythm',num(ctx.weekly_hours) ? ctx.weekly_hours + ' hours / week' : '']];
    const dl = $('context-list'); dl.replaceChildren();
    for (const [label,value,pending] of rows) {
      if (!value && !pending) continue;
      const row = element('div',value ? 'known' : '');
      row.append(element('dt','',label), element('dd',value ? '' : 'pending',value || pending)); dl.append(row);
    }
    $('rail-hint').textContent = done ? 'This route reflects your answers. Revise a reply to explore another option.' : ctx.track_title ? 'These choices shape your project and how your weeks are planned.' : 'Your choices appear here as the conversation unfolds.';
  }
  function thread(turn) {
    const entries = Array.isArray(turn.transcript) ? turn.transcript : [];
    $('thread-wrap').hidden = !entries.length; $('thread-list').replaceChildren();
    $('thread-count').textContent = entries.length ? '(' + entries.length + ')' : '';
    for (const [idx,item] of entries.entries()) {
      const li = element('li'); li.append(element('p','asked',txt(saved.questions[idx]||item.question)),element('p','answered',txt(item.answer))); $('thread-list').append(li);
    }
  }
  const normalizeSearch = value => txt(value).normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  // Server metadata is preferred. A defensive grouping fallback keeps older
  // responses and any newly introduced labels browsable without fake choices.
  function fallbackGroup(label) {
    const t = normalizeSearch(label);
    if (/medicine|medical|dentistry|dentist|nursing|health|pharmacy|physio|veterinar/.test(t)) return 'Health & Medicine';
    if (/agricultur|environment|conservation|forestry|horticultur/.test(t)) return 'Agriculture & Environment';
    if (/backend|frontend|computer|software|data|cyber|cloud|mobile|agentic|language models|machine learning|programming|technology/.test(t)) return 'Computing & Technology';
    if (/engineering|architecture|construction|built environment|industrial|civil|mechanical|electrical|chemical/.test(t)) return 'Engineering & Built Environment';
    if (/science|mathematics|physics|chemistry|biology|astronom|research/.test(t)) return 'Science & Mathematics';
    if (/business|commerce|account|finance|banking|economics|management|marketing|entrepreneur/.test(t)) return 'Business & Commerce';
    if (/law|public policy|government|politic|public service|education|teaching|psychology|sociology|social/.test(t)) return 'Society & Public Service';
    if (/arts|design|visual|animation|media|journalism|film|music|writing|literature|humanities|language|fashion|photograph/.test(t)) return 'Arts, Design & Humanities';
    return 'Other fields';
  }
  function fieldCatalog(turn, labels) {
    const supplied = Array.isArray(turn.field_catalog) ? turn.field_catalog : [];
    const meta = new Map(supplied.filter(x => x && typeof x.title === 'string').map(x => [x.title,x]));
    // Only ever send currently offered labels. Metadata is supplementary, not
    // a separate source of truth for choices.
    return [...new Set(labels)].map(title => {
      const info = meta.get(title) || {};
      const group = txt(info.group).trim() || fallbackGroup(title);
      const description = txt(info.description).trim().slice(0,180);
      return {title,group,description,search:normalizeSearch([title,group,description,...allText(info.keywords)].join(' '))};
    });
  }
  function matchesSearch(item, words) {
    // Short abbreviations such as AI, ML and IT must match whole terms, not
    // unrelated words like training or clinical. Longer partial terms
    // support natural searches (med -> medicine, medical).
    const tokens = item.search.split(' ');
    return words.every(word=>word.length<=2?tokens.includes(word):item.search.includes(word));
  }
  function paintFields({focus = false} = {}) {
    const query = normalizeSearch($('field-query').value), groupMode = !query && !activeGroup;
    $('field-clear').hidden = !$('field-query').value;
    $('field-total').textContent = fieldItems.length + (fieldItems.length === 1 ? ' field' : ' fields');
    $('field-nav').hidden = groupMode;
    $('field-active').textContent = query ? 'Search results' : activeGroup;
    $('field-groups').hidden = !groupMode; $('field-groups').replaceChildren();
    $('field-results').hidden = groupMode; $('field-results').replaceChildren();
    $('field-more').hidden = true;
    if (groupMode) {
      const groups = new Map();
      for (const item of fieldItems) {
        if (!groups.has(item.group)) groups.set(item.group, []);
        groups.get(item.group).push(item);
      }
      $('field-status').textContent = groups.size === 1 ? 'One field group' : groups.size + ' groups to explore';
      for (const [title,items] of groups) {
        const card = button('','field-group',() => {activeGroup = title; fieldLimit = FIELD_BATCH; paintFields({focus:true});});
        const top=element('span','field-group-top'), count=element('span','field-group-count',String(items.length).padStart(2,'0'));
        const arrow=element('span','field-arrow','↗');arrow.setAttribute('aria-hidden','true');
        top.append(count,arrow);
        const examples=items.slice(0,2).map(item=>item.title).join(' · ');
        card.setAttribute('aria-label',title+': '+items.length+(items.length===1?' field. ':' fields. ')+examples);
        card.append(top,element('span','field-group-name',title),element('span','field-group-examples',examples));
        $('field-groups').append(card);
      }
      if (focus) $('field-groups').querySelector('button')?.focus();
    } else {
      const words=query.split(' ').filter(Boolean);
      const items=fieldItems.filter(item => query ? matchesSearch(item,words) : item.group===activeGroup);
      $('field-status').textContent= items.length ? 'Showing '+Math.min(fieldLimit,items.length)+' of '+items.length+' matching fields' :
        'No matching field. Try another search, or describe your interest in the reply above.';
      for (const item of items.slice(0,fieldLimit)) {
        const choice=button('','field-choice',()=>send(item.title));
        const content=element('span','field-choice-copy');
        if (query) content.append(element('span','field-choice-group',item.group));
        content.append(element('span','field-choice-name',item.title));
        if (item.description && item.description !== item.title) content.append(element('span','field-choice-desc',item.description));
        const arrow=element('span','field-arrow','→');arrow.setAttribute('aria-hidden','true');
        choice.append(content,arrow); $('field-results').append(choice);
      }
      if (items.length > fieldLimit) {
        $('field-more').hidden=false;
        $('field-more').textContent='Show '+Math.min(FIELD_BATCH,items.length-fieldLimit)+' more fields';
      }
      if (focus) $('field-active').focus({preventScroll:true});
    }
    refreshControls();
  }
  function resetFields() {
    activeGroup=''; fieldLimit=FIELD_BATCH; $('field-query').value=''; fieldItems=[];
  }
  function choices() {
    const items = allText(current && current.suggestions);
    const container = $('suggestions'); container.replaceChildren(); $('suggestion-wrap').hidden = !items.length;
    const catalogStep = items.length > 0 && (
      (current.phase === 'interest' && (!saved.history.length || items.length > 7)) ||
      (Array.isArray(current.field_catalog) && current.field_catalog.length > 0 && items.length > 5) ||
      (current.phase === 'clarify' && !txt(current.context?.domain_title) && items.length > 8)
    );
    $('field-browser').hidden = !catalogStep;
    container.hidden = catalogStep;
    $('options-label').textContent = catalogStep ? 'Or discover a direction' : saved.history.length ? 'Or choose a reply' : 'Or try a starting point';
    if (catalogStep) {
      resetFields();
      fieldItems = fieldCatalog(current,items); paintFields();
      return;
    }
    const limit = 5;
    for (const label of (expanded ? items : items.slice(0,limit))) container.append(button(label,'chip',() => send(label)));
    if (items.length > limit) {
      const more = button(expanded ? 'Show fewer' : '+ ' + (items.length - limit) + ' more','more',() => {
        expanded = !expanded; choices();
        const btn = expanded ? container.querySelectorAll('button')[limit] : container.querySelector('.more'); if(btn) btn.focus();
      });
      more.setAttribute('aria-expanded',String(expanded)); container.append(more);
    }
  }
  function phaseHelp(turn) {
    if (!saved.history.length) return 'Science, commerce, arts, medicine, engineering and more. Try “I enjoy biology and helping people” or “I’m interested in finance.”';
    if (turn.phase === 'clarify') return 'Pick what feels closest, or say it another way. You’re not locked into a choice.';
    if (turn.phase === 'time') return 'An estimate is enough. Your pace sets the size of each week.';
    if (turn.phase === 'focus') return 'Choose a direction or tell us what kind of work you enjoy.';
    return '';
  }
  function clearError() { $('error').hidden = true; $('error').replaceChildren(); }
  function showError(message,retry) {
    const box = $('error'); box.replaceChildren(element('p','',message)); if (retry) box.append(button('Try again','secondary',retry)); box.hidden = false;
  }
  function animate(node) { node.classList.remove('enter'); void node.offsetWidth; node.classList.add('enter'); }
  function render(result, moveFocus = false) {
    const done = result.done === true; $('conversation-area').hidden = done; $('roadmap').hidden = !done;
    $('desk-mode').textContent = done ? 'YOUR LEARNING ROUTE' : 'THE CONVERSATION';
    $('turn-label').textContent = done ? 'ROUTE READY' : 'REPLY ' + String(saved.history.length + 1).padStart(2,'0');
    $('intro-sub').textContent = done ? 'A project, a pace and a place to start. Your plan is ready to explore.' : 'Whatever you’re studying, start with what interests you. Each reply shapes your next question and the learning route you’ll explore.';
    notes(result.context || {}, done); thread(result);
    if (done) { displayPlan(result.roadmap); }
    else {
      $('phase').textContent = (phaseNames[result.phase] || 'Your next step')+(saved.questions[saved.history.length]?' · AI-assisted':''); $('question').textContent = saved.questions[saved.history.length]||result.question;
      $('question-help').textContent = [phaseHelp(result),aiFallback?'AI assistance was unavailable; this local question keeps your path moving.':''].filter(Boolean).join(' '); $('answer').value = saved.draft;
      $('answer').placeholder = saved.history.length ? 'Your reply…' : 'e.g. I love science, art or business…'; choices();
      if (saved.history.length >= 20) showError('This conversation has reached its limit. Revise the last answer or start a new path.',null);
    }
    const heading = done ? $('plan-title') : $('question');
    if (moveFocus) { animate(done ? $('roadmap') : $('conversation-area')); heading.focus({preventScroll:true}); if (heading.getBoundingClientRect().top < 0 || heading.getBoundingClientRect().top > innerHeight * .8) heading.scrollIntoView({block:'center'}); }
    say(done ? 'Your learning roadmap is ready.' : 'Current question: ' + (saved.questions[saved.history.length]||result.question));
  }
  async function evaluate(history, {changed = false, draft = saved.draft, focus = true, ai = false} = {}) {
    if (busy) return; const ticket = ++seq; busy = true; expanded = false; clearError(); clearAssist(); refreshControls();
    try {
      const result = await http('/api/conversation',{history});
      if (ticket !== seq) return;
      if (!result || typeof result.question !== 'string' || typeof result.done !== 'boolean' || (result.done && !result.roadmap)) throw Error();
      aiFallback=false; const keep=saved.questions.slice(0,history.length+1);
      if(ai && optIn && !result.done && history.length) {
        try {
          const generated=await http('/api/followup',{history,consent:true},12000);
          if(ticket!==seq)return;
          if(generated.source==='groq'&&typeof generated.question==='string'&&generated.question.length<=220) keep[history.length]=generated.question;
          else { keep[history.length]=null; aiFallback=true; }
        } catch (_) { keep[history.length]=null; aiFallback=true; }
      }
      saved = {history: history.slice(),draft: result.done ? '' : draft,checks: changed ? [] : saved.checks,questions:keep};
      current = result; persist(); render(result,focus);
    } catch (err) {
      if (ticket !== seq) return;
      if (!current) { $('phase').textContent='Connection'; $('question').textContent='Your fieldguide couldn’t open.'; $('question-help').textContent='Your saved answers haven’t been changed.'; }
      const msg = err.status === 422 ? 'This sequence of replies wasn’t accepted. Revise the last answer or start over.' : 'SkillPath couldn’t load the next step. Your last saved answers are still here.';
      showError(msg,() => evaluate(history,{changed,draft,focus}));
    } finally { if(ticket === seq){busy = false; refreshControls();} }
  }
  function send(value, ai=false) {
    const clean = txt(value).trim(); if (!current || current.done || busy || assistBusy || !clean || clean.length > 400 || saved.history.length >= 20) return;
    evaluate([...saved.history,clean],{changed:true,draft:'',ai});
  }
  function stageTiming(stage) {
    const a = num(stage.start_week), b = num(stage.end_week);
    return a && b ? (a === b ? 'Week ' + a : 'Weeks ' + a + '–' + b) : num(stage.weeks) ? stage.weeks + (stage.weeks === 1 ? ' week' : ' weeks') : '';
  }
  function toggleCheck(id, value) {
    if (value && !saved.checks.includes(id)) saved.checks.push(id); else if (!value) saved.checks = saved.checks.filter(k => k !== id);
    persist();
  }
  function check(id, label, cls, callback) {
    const wrapper = element('label',cls), input = element('input'); input.type = 'checkbox'; input.checked = saved.checks.includes(id); input.setAttribute('aria-label',label);
    input.addEventListener('change',() => { toggleCheck(id,input.checked); if(callback) callback(input.checked); }); wrapper.append(input); return wrapper;
  }
  function planBlock(title) { const s = element('section','road-block'); s.append(element('h3','',title)); return s; }
  function displayPlan(data) {
    const root = $('roadmap'); root.replaceChildren();
    const top = element('div','road-head'), title = element('h2','',txt(data.track_title) || 'Your learning roadmap');
    title.id = 'plan-title'; title.tabIndex = -1;
    top.append(element('p','road-label','FIELDGUIDE / PERSONAL ROADMAP'),title,element('p','',txt(data.summary)));
    const meta = element('div','road-meta'); for(const item of [txt(data.domain_title),num(data.weeks) && data.weeks + (data.weeks === 1?' week':' weeks'),num(data.weekly_hours) && data.weekly_hours + ' h/week']) if(item) meta.append(element('span','pill',item)); top.append(meta);
    if(txt(data.career_direction || data.career_role)){const role=element('p','career-role');role.append(element('span','road-label','ROLE TO EXPLORE'),document.createTextNode(data.career_direction || data.career_role));top.append(role);}
    if(num(data.weeks)) top.append(element('p','estimate-note','Estimated time for this learning plan, not the time needed to earn a qualification or become job-ready.'));
    const actions = element('div','road-actions'); actions.append(button('Download PDF','primary',() => downloadPlan(data)),button('Print','secondary',() => window.print())); top.append(actions); root.append(top);
    const why = allText(data.why);
    if(why.length) { const details = element('details','road-extras'), list = element('ul');details.append(element('summary','','Why this path fits your replies'));for(const v of why)list.append(element('li','',v));details.append(list);root.append(details); }
    if(txt(data.education_note).trim()){
      const qualification=element('section','qualification-note');
      qualification.append(element('h3','','Education & qualifications'),element('p','',data.education_note),
        element('p','qualification-caution','This is an exploration roadmap, not a degree, accredited qualification or professional license. Verify entry, registration and practice requirements with the relevant local authority.'));
      root.append(qualification);
    }
    if(txt(data.next_action)){const n=element('div','next-action');n.append(element('p','kicker','YOUR FIRST MOVE'),element('p','',data.next_action));root.append(n);}
    if(Array.isArray(data.stages) && data.stages.length){
      const sec = planBlock('Learning milestones'), list = element('ol','stage-list');
      sec.append(element('p','body','Check off a stage when you can show the deliverable.'));
      for(const [i,s] of data.stages.entries()){
        const id = 'stage:' + (/^[\w-]{1,100}$/.test(txt(s.id)) ? s.id : String(i));
        const li = element('li','stage'); li.classList.toggle('completed',saved.checks.includes(id));
        const timing = [stageTiming(s),num(s.hours) && s.hours + ' hours'].filter(Boolean).join(' · ');
        li.append(check(id,'Mark complete: ' + txt(s.title),'stage-marker',v => li.classList.toggle('completed',v)),
          element('div','road-label',timing || 'Stage ' + (i+1)),element('h4','',txt(s.title)));
        const topics = allText(s.topics).join(' · ') || txt(s.topics);
        if(topics) li.append(element('p','',topics));
        if(s.deliverable){const p=element('p');p.append(element('strong','','Deliverable: '),document.createTextNode(txt(s.deliverable)));li.append(p);}
        list.append(li);
      }
      sec.append(list);root.append(sec);
    }
    if(data.project && data.project.title){const sec=planBlock('Your learning project'),card=element('div','capstone');card.append(element('h4','',data.project.title),element('p','',txt(data.project.brief))); const criteria=allText(data.project.acceptance);
      if(criteria.length){card.append(element('p','road-label','READY TO SHOW WHEN'));criteria.forEach((c,i)=>{const box=check('test:'+i,c,'milestone');box.append(document.createTextNode(c));card.append(box);});}sec.append(card);root.append(sec);}
    const resources = Array.isArray(data.resources) ? data.resources.filter(r => r && txt(r.label) && safeURL(r.url)) : [];
    if(resources.length){const sec=planBlock('Further reading'),list=element('ul','resource-list');for(const r of resources){const a=element('a','',r.label + ' ↗');a.href=safeURL(r.url);a.target='_blank';a.rel='noopener noreferrer';const li=element('li');li.append(a);list.append(li);}sec.append(list);root.append(sec);}
    const entries = Array.isArray(current.transcript) ? current.transcript : [];
    if(entries.length){const details=element('details','road-extras'),list=element('ol','plan-thread');details.append(element('summary','','Review your conversation'));for(const [idx,t] of entries.entries()){const li=element('li');li.append(element('p','asked',txt(saved.questions[idx]||t.question)),element('p','answered',txt(t.answer)));list.append(li);}details.append(list);root.append(details);}
    if(txt(data.disclaimer))root.append(element('p','disclaimer',data.disclaimer));
  }
  function downloadPlan(plan) {
    try {
      const content=globalThis.SkillPathPDF.create(plan,saved.checks,safeURL);
      const url=URL.createObjectURL(new Blob([content],{type:'application/pdf'}));
      const a=element('a');a.href=url;a.download='skillpath-'+(txt(plan.track_title).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')||'roadmap')+'.pdf';
      document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
      say('Your PDF roadmap is ready to download.');
    } catch (_) { say('PDF export was unavailable. Choose Print to save your plan as a PDF.'); showError('PDF export was unavailable. Choose Print to save your plan as a PDF.',null); }
  }
  async function getMatch() {
    const raw=$('answer').value.trim(),ticket=++assistToken;
    if (!optIn || !raw || busy || assistBusy || !current || current.done) return;
    // Consent is specific to clicking this named provider action, not normal submits/chips.
    assistBusy=true;const target=$('match');target.replaceChildren(element('p','','Looking for a match…'));refreshControls();
    try {
      const data=await http('/api/interpret',{history:saved.history.slice(),text:raw,consent:true},10000);
      if(ticket !== assistToken || $('answer').value.trim()!==raw) return;
      const choice=txt(data.choice), usable=allText(current.suggestions).includes(choice);
      target.replaceChildren(element('p','',usable?'Suggested match: '+choice+'.':'No match returned. You can still send your own words or choose a reply.'));
      if(usable)target.append(button('Use “'+choice+'”','secondary',()=>send(choice)));
    } catch (_) { if(ticket===assistToken)target.replaceChildren(element('p','','The optional matcher is unavailable. Your original reply still works.')); }
    finally { if(ticket===assistToken){assistBusy=false;refreshControls();} }
  }
  $('reply-form').addEventListener('submit',e=>{e.preventDefault();send($('answer').value);});
  $('answer').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send(e.target.value);}});
  $('answer').addEventListener('input',()=>{saved.draft=$('answer').value.slice(0,400);$('match').replaceChildren();persist();refreshControls();});
  $('field-query').addEventListener('input',()=>{activeGroup='';fieldLimit=FIELD_BATCH;paintFields();});
  $('field-query').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing)e.preventDefault();});
  $('field-clear').addEventListener('click',()=>{$('field-query').value='';activeGroup='';fieldLimit=FIELD_BATCH;paintFields();$('field-query').focus();});
  $('field-all').addEventListener('click',()=>{$('field-query').value='';activeGroup='';fieldLimit=FIELD_BATCH;paintFields({focus:true});});
  $('field-more').addEventListener('click',()=>{const old=fieldLimit;fieldLimit+=FIELD_BATCH;paintFields();$('field-results').querySelectorAll('button')[old]?.focus();});
  $('back').addEventListener('click',()=>{if(!saved.history.length||busy||assistBusy)return;evaluate(saved.history.slice(0,-1),{changed:true,draft:saved.history[saved.history.length-1]});});
  $('about-button').addEventListener('click',()=>$('about-dialog').showModal());
  $('reset').addEventListener('click',()=>$('reset-dialog').showModal());$('reset-cancel').addEventListener('click',()=>$('reset-dialog').close());
  $('reset-confirm').addEventListener('click',()=>{$('reset-dialog').close();saved=emptyState();discarded=false;current=null;clearAssist();persist();$('answer').value='';$('roadmap').replaceChildren();$('thread-list').replaceChildren();$('thread').open=false;$('thread-wrap').hidden=true;$('question').textContent='Opening a fresh fieldguide…';$('question-help').textContent='';$('phase').textContent='';$('suggestions').replaceChildren();$('suggestion-wrap').hidden=true;$('roadmap').hidden=true;$('conversation-area').hidden=false;notes({},false);evaluate([]);});
  $('interpret').addEventListener('click',getMatch);
  $('ai-followup').addEventListener('click',()=>send($('answer').value,true));
  $('answer').value=saved.draft;notes({},false);persist();refreshControls();evaluate(saved.history,{focus:false});
  http('/api/health').then(h=>{optIn=h.provider_configured===true;refreshControls();}).catch(()=>{optIn=false;refreshControls();});
})();
