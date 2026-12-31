"""Local portfolio and versioned lifecycle exercises."""
JS = r"""
'use strict';
function lifeEdit(parent,request,row){
  const title=row?null:field(parent,'Lifecycle title','Sample services · closing and renewals');
  const editor=field(parent,'Lifecycle inputs',pretty(request),22);
  const day=field(parent,'Review as of',request.as_of);day.type='date';
  add(parent,'p','The date field overrides as_of in the JSON. Check the operative version, dates, calendars and every supporting quote before saving.');
  function data(){
    const raw=editor.value.trim();
    if(!raw.startsWith('{')||!day.value)throw Error('Provide a request object and review date.');
    JSON.parse(raw);return raw
  }
  button(parent,'Preview assessment',async()=>{
    const out=reset(),raw=data(),when=day.value;
    const report=await rawReview('lifecycle-preview','{"as_of":'+JSON.stringify(when)+',"request":'+raw+'}');
    if(raw===editor.value.trim()&&when===day.value)lifeReport(out,report)
  });
  button(parent,row?'Save new revision':'Save lifecycle matter',async()=>{
    const meta=row?{revision:row.revision}:{title:title.value};
    const raw=JSON.stringify({...meta,actor:$('actor').value,as_of:day.value}).slice(0,-1)+',"request":'+data()+'}';
    const result=await rawReview('matters/'+(row?row.id+'/':'')+'lifecycle',raw);
    await display(result,false)
  });
  const reset=reportBox(parent);
  editor.oninput=day.oninput=()=>{parent.lastElementChild.hidden=true}
}
function lifeReport(parent,r){
  add(parent,'h2',r.status+' · '+r.as_of);
  for(const b of r.blockers)add(parent,'p',b);
  for(const [key,title] of [['execution','Instruments'],['conditions','Closing checklist'],['obligations','Obligations and renewals']]){
    const part=r[key];if(!part)continue;
    add(parent,'h3',title);
    if(part.operative)add(details(parent,'Consolidated wording · '+part.operative.version),'pre',part.operative.text);
    for(const item of part.rows){
      const line=[item.title||item.id,item.state,item.owner,item.due||item.due_date||item.effective_on].filter(Boolean);
      const d=details(parent,line.join(' · '));add(d,'pre',pretty(item))
    }
  }
  add(parent,'p','Recorded facts only. Verify authority, dates and completeness independently. No notice, waiver or approval is issued.')
}
async function lifeDisplay(row,old){
  const history=await api(base+'/'+row.id+'/history');await refresh();
  screen(row.title,'Revision '+row.revision+' · '+row.actor+' · '+row.created_at+' · '+row.id);
  if(old)button(work,'Open latest revision',()=>openRow(row.id));
  lifeReport(work,row.data.report);
  if(canExport)download(work,'Save revision record',pretty(row),'lifecycle-'+row.id+'-r'+row.revision+'.json');
  const log=details(work,'Revision history · '+history.length);
  for(const h of history.slice().reverse())button(log,'r'+h.revision+' · '+h.actor+' · '+h.created_at,()=>openRow(row.id,h.revision));
  add(details(work,'Source snapshot'),'pre',pretty(row.data.request));
  if(canEdit&&!old)lifeEdit(details(work,'Update evidence or assessment date'),row.data.request,row)
}
$('life').onclick=()=>task(async()=>{
  const sample=await api('/lifecycle',{action:'example'});
  screen('New lifecycle matter','Start with a fictional execution register and two amendments. Edit all inputs before use. The saved review includes full source text.');
  lifeEdit(work,sample,null)
});
$('portfolio').onclick=()=>task(async()=>{
  const rows=await api('/portfolio');
  screen('Lifecycle dashboard','Latest saved assessments only. Check each review date. Change dates manually and save a fresh revision to update reminders.');
  if(!rows.length)add(work,'p','No accessible lifecycle matters.');
  for(const row of rows){
    const card=add(work,'section');
    button(card,row.title+' · r'+row.revision,()=>openRow(row.id));
    add(card,'h2',row.status+' · as of '+row.as_of);
    for(const b of row.blockers)add(card,'p',b);
    for(const d of row.dates)add(card,'p',[d.title,d.state,d.owner,'Due '+(d.due||'unconfirmed'),d.reminder&&'Reminder '+d.reminder].filter(Boolean).join(' · '))
  }
});
$('obligations').onclick=()=>task(()=>exampleTool('obligations','Obligation dates','Check recorded triggers, renewal notice windows, reminders and completions.'));
$('closing').onclick=()=>task(()=>exampleTool('closing','Closing conditions','Check dated evidence, waiver authority and dependencies.'));
$('executed').onclick=()=>task(()=>exampleTool('executed','Execution history','Compare supplied baseline and reported execution, then replay declared amendments.'));
"""
