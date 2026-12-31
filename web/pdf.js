/* SkillPath printable fieldguide: a dependency-free, local, text-based PDF.
   No network calls, conversation export, or remote document generation. */
globalThis.SkillPathPDF = (() => {
  'use strict';
  const W=595, H=842, M=48, LIMIT=752;
  const ink='0.13 0.22 0.19', green='0.12 0.29 0.24', muted='0.34 0.40 0.37', accent='0.86 0.92 0.80';
  const str=v=>typeof v==='string'?v:'';
  const list=v=>Array.isArray(v)?v.filter(x=>typeof x==='string'&&x.trim()):[];
  const numeric=v=>Number.isFinite(v)&&v>0?v:null;
  const plain=v=>str(v).normalize('NFKC').replace(/[\u2010-\u2015\u2212]/g,'-').replace(/[‘’]/g,"'").replace(/[“”]/g,'"').replace(/…/g,'...').replace(/[•·]/g,' / ').replace(/\s+/g,' ').trim();
  const pdfText=v=>plain(v).replace(/[^\x20-\x7e\xa0-\xff]/g,'?').replace(/[()\\]/g,'\\$&').replace(/[\xa0-\xff]/g,c=>'\\'+c.charCodeAt(0).toString(8).padStart(3,'0'));
  const width=(s,size,bold=false)=>Array.from(s).reduce((a,c)=>a+(/[ilI.,'!:;|]/.test(c)?0.27:/[mwMW@%&]/.test(c)?0.91:/[A-Z]/.test(c)?0.69:/[0-9]/.test(c)?0.56:c===' '?0.29:0.57),0)*size*(bold?1.06:1);
  function wrap(v,size,max,bold=false){
    const words=plain(v).split(' ').filter(Boolean), lines=[];let line='';
    for(let word of words){
      if(line&&width(line+' '+word,size,bold)>max){lines.push(line);line='';}
      while(width(word,size,bold)>max){let n=1;while(n<word.length&&width(word.slice(0,n+1),size,bold)<=max)n++;lines.push(word.slice(0,n));word=word.slice(n);}
      if(word)line+= (line?' ':'')+word;
    }
    if(line)lines.push(line);return lines;
  }
  function create(plan,checks=[],urlFilter=()=>null){
    if(!plan||typeof plan!=='object'||!str(plan.track_title))throw new Error('No learning roadmap available');
    const completed=new Set(checks), pages=[];
    let page,y;
    const line=(x,top,v,size=11,bold=false,color=ink)=>page.ops.push(color+' rg BT /'+(bold?'F2':'F1')+' '+size+' Tf 1 0 0 1 '+x+' '+(H-top)+' Tm ('+pdfText(v)+') Tj ET');
    const box=(x,top,w,h,color)=>page.ops.push(color+' rg '+x+' '+(H-top-h)+' '+w+' '+h+' re f');
    const rule=(top)=>box(M,top,W-2*M,0.7,'0.81 0.85 0.82');
    function start(){
      page={ops:[],links:[]};pages.push(page);box(0,0,W,7,green);
      line(M,35,'SKILLPATH / CAREER FIELDGUIDE',10,true,green);
      y=67;
    }
    function ensure(n){if(y+n>LIMIT)start();}
    function paragraph(v,{size=11,bold=false,color=ink,indent=0,leading=size+4,after=6,link=null}={}){
      const lines=wrap(v,size,W-2*M-indent-3,bold);
      for(const s of lines){ensure(leading);line(M+indent,y,s,size,bold,color);
        if(link)page.links.push({url:link,x:M+indent,y:H-y-3,w:Math.min(W-2*M-indent,width(s,size,bold)+2),h:size+5});
        y+=leading;
      }
      if(lines.length)y+=after;
    }
    function section(v,keep=70){ensure(keep);y+=14;rule(y-19);paragraph(v,{size:16,bold:true,color:green,after:8});}
    function bullet(v,prefix='- '){paragraph(prefix+v,{indent:9,after:4});}
    function stageTiming(s){const a=numeric(s.start_week),b=numeric(s.end_week);return a&&b?(a===b?'Week '+a:'Weeks '+a+'-'+b):numeric(s.weeks)?s.weeks+' week'+(s.weeks===1?'':'s'):'';}
    start();
    paragraph('PERSONAL LEARNING ROADMAP',{size:10,bold:true,color:muted,after:19});
    paragraph(plan.track_title,{size:32,bold:true,color:green,leading:37,after:10});
    paragraph(plan.domain_title,{size:12,bold:true,color:muted});
    paragraph(plan.summary,{size:12,leading:17,after:10});
    const rhythm=[numeric(plan.weeks)&&plan.weeks+' week'+(plan.weeks===1?'':'s'),numeric(plan.weekly_hours)&&plan.weekly_hours+' hours / week'].filter(Boolean).join('  |  ');
    if(rhythm){ensure(36);box(M,y-13,W-2*M,27,accent);line(M+11,y+4,rhythm,12,true,green);y+=29;}
    if(str(plan.career_direction||plan.career_role))paragraph('Role to explore: '+(plan.career_direction||plan.career_role),{bold:true,after:9});
    if(numeric(plan.weeks))paragraph('Estimated time for this learning plan, not the time needed to earn a qualification or become job-ready.',{size:10,color:muted});
    if(list(plan.why).length){section('Why this path fits');list(plan.why).forEach(v=>bullet(v));}
    if(str(plan.education_note).trim()){
      section('Education & qualifications');
      paragraph(plan.education_note);
      paragraph('This is an exploration roadmap, not a degree, accredited qualification or professional license. Verify entry, registration and practice requirements with the relevant local authority.',{size:10,color:muted});
    }
    if(str(plan.next_action)){section('Your first move');paragraph(plan.next_action,{size:12,leading:17});}
    if(Array.isArray(plan.stages)&&plan.stages.length){
      // Keep the section heading together with the first milestone, rather
      // than leaving a heading alone at the bottom of the preceding page.
      section('Learning milestones',140);
      for(const [i,s] of plan.stages.entries()){
        if(!s||typeof s!=='object')continue;
        ensure(81);
        const id='stage:'+(/^[\w-]{1,100}$/.test(str(s.id))?s.id:String(i));
        const timing=[stageTiming(s),numeric(s.hours)&&s.hours+' hours'].filter(Boolean).join('  |  ');
        paragraph((completed.has(id)?'[x] ':'[ ] ')+'MILESTONE '+(i+1)+(timing?'  |  '+timing:''),{size:10,bold:true,color:muted,after:2});
        paragraph(s.title,{size:14,bold:true,after:4});
        const topics=list(s.topics).join(', ')||str(s.topics);
        if(topics)paragraph('Topics: '+topics,{indent:10,after:3});
        if(str(s.deliverable))paragraph('Deliverable: '+s.deliverable,{indent:10,after:10});
      }
    }
    if(plan.project&&str(plan.project.title)){
      section('Your learning project',100);
      paragraph(plan.project.title,{size:17,bold:true,color:green,after:6});
      paragraph(plan.project.brief,{after:8});
      if(list(plan.project.acceptance).length){
        ensure(35);paragraph('READY TO SHOW WHEN',{size:10,bold:true,color:muted,after:5});
        list(plan.project.acceptance).forEach((v,i)=>bullet(v,completed.has('test:'+i)?'[x] ':'[ ] '));
      }
    }
    const resources=Array.isArray(plan.resources)?plan.resources.map(r=>r&&({label:str(r.label),url:urlFilter(r.url)})).filter(r=>r&&r.label&&r.url):[];
    if(resources.length){section('Further reading',90);for(const r of resources){ensure(36);paragraph(r.label,{bold:true,after:0});paragraph(r.url,{size:9,color:green,indent:9,after:5,link:r.url});}}
    if(str(plan.disclaimer)){section('A note on this roadmap');paragraph(plan.disclaimer,{size:10,color:muted});}
    const objects=['<< /Type /Catalog /Pages 2 0 R >>','', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>'];
    const add=value=>{objects.push(value);return objects.length;};
    const kids=[];
    for(let i=0;i<pages.length;i++){
      page=pages[i];rule(775);
      line(M,798,'SkillPath - a guide to exploring your next step',9,false,muted);
      line(W-M-70,798,'Page '+(i+1)+' / '+pages.length,9,true,green);
      const stream=page.ops.join('\n')+'\n', content=add('<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream');
      const annots=page.links.map(l=>add('<< /Type /Annot /Subtype /Link /Rect ['+[l.x,l.y,l.x+l.w,l.y+l.h].map(n=>n.toFixed(2)).join(' ')+'] /Border [0 0 0] /A << /S /URI /URI ('+pdfText(l.url)+') >> >>'));
      kids.push(add('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+W+' '+H+'] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents '+content+' 0 R'+(annots.length?' /Annots ['+annots.map(n=>n+' 0 R').join(' ')+']':'')+' >>'));
    }
    objects[1]='<< /Type /Pages /Kids ['+kids.map(n=>n+' 0 R').join(' ')+'] /Count '+kids.length+' >>';
    const info=add('<< /Title (SkillPath - '+pdfText(plan.track_title)+') /Author (SkillPath) /Subject (Personal learning roadmap) >>');
    let pdf='%PDF-1.4\n',offsets=[0];
    objects.forEach((obj,i)=>{offsets.push(pdf.length);pdf+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';});
    const xref=pdf.length;pdf+='xref\n0 '+offsets.length+'\n0000000000 65535 f \n'+offsets.slice(1).map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size '+offsets.length+' /Root 1 0 R /Info '+info+' 0 R >>\nstartxref\n'+xref+'\n%%EOF\n';
    return new TextEncoder().encode(pdf);
  }
  return Object.freeze({create});
})();
