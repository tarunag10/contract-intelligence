"""Workspace screens for counsel and assurance tools."""
JS = r"""
'use strict';
async function rawReview(path,body){
  const res=await fetch('/api/v1/'+path,{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body});
  if(!res.ok)throw Error(await res.json());
  return res.json()
}
function renderReview(out,r,name){
  if(!r.status)throw Error('Supply an assessment request.');
  add(out,'h2','Result · '+r.status);
  for(const reason of r.blockers||[])add(out,'p',typeof reason==='string'?reason:pretty(reason));
  if(r.legal_blockers){add(out,"h3","Legal review pending");for(const b of r.legal_blockers)add(out,"p",b.replaceAll("_"," "))}
  if(r.narrative||r.text){
    add(out,'pre',r.narrative||r.text);
    if(r.status!=='blocked'||r.narrative)download(out,'Save internal draft',r.narrative||r.text,name+'.txt')
  }
  if(r.negotiation)add(out,'pre',pretty(r.negotiation));
  if(r.commercial){
    for(const k of ['key_terms','interactions','issues','recommendations','coverage','decisions'])
      add(details(out,k.replace('_',' ')),'pre',pretty(r.commercial[k]));
    add(details(out,'Jurisdiction evidence'),'pre',pretty(r.questions))
  }else add(out,'pre',pretty(r));
  download(out,'Save evidence record',pretty(r),name+'.json')
}
async function exampleTool(name,title,description,initial=null){
  const sample=initial||await api('/'+name,{action:'example'});
  screen(title,description+(initial?'':' Replace all fictional values before use.'));
  const editor=field(work,'Editable example',pretty(sample),19);
  button(work,'Run check',async()=>{
    const value=editor.value,out=reset(),report=await rawReview(name,value);
    if(value===editor.value){
      renderReview(out,report,name);
      if(name==='execution-intake'&&report.request)download(out,'Save replay input',pretty(report.request),'executed-request.json')
    }
  });
  const reset=reportBox(work);
  editor.oninput=()=>{work.lastElementChild.hidden=true}
}
async function transactionScreen(){
  const {forms}=await api('/transaction',{action:'catalogue'});
  screen('Transaction drafts','Short teaching drafts only. Check local law, mandate and all supporting documents. Selecting a new instrument resets the exercise.');
  const menu=pick(work,'Instrument',forms.map(f=>[f.id,f.title]));
  const mode=pick(work,'Starting values',[['example','Fictional example'],['blank','Empty terms']]);
  const body=add(work,'div');
  function load(){
    body.replaceChildren();
    const f=forms.find(x=>x.id===menu.value),sample=mode.value==='example';
    const label=x=>x.replaceAll('_',' ');
    const choices=xs=>[...sample?[]:[['','Choose…']],...xs.map(x=>[x,label(x)])];
    const role=pick(body,'Acting for',choices(f.roles));
    const options={},fields={};
    add(body,'h2','Negotiating choices');
    for(const o of f.options){
      options[o.id]=pick(body,o.label,choices(o.choices));
      if(sample)options[o.id].value=f.example.variants[o.id]
    }
    add(body,'h2','Terms');
    for(const item of f.fields){
      const input=field(body,item.label,sample?item.sample:'');
      if(item.type==='date')input.type='date';
      if(item.type==='integer')input.inputMode='numeric';
      fields[item.id]=input
    }
    let generation=0;
    function update(){
      generation++;body.lastElementChild.hidden=true;
      for(const item of f.fields){
        fields[item.id].parentElement.hidden=!Object.entries(item.required_if).every(([k,v])=>options[k].value===v)
      }
    }
    button(body,'Run check',async()=>{
      const stamp=generation,out=reset(),answers={},variants={};
      if(!role.value)throw Error('Choose a party first.');
      for(const [key,node] of Object.entries(options))variants[key]=node.value;
      for(const item of f.fields){
        const node=fields[item.id];
        if(node.parentElement.hidden)continue;
        const v=node.value;
        answers[item.id]=item.type==='integer'&&/^[0-9]{1,13}$/.test(v)?Number(v):v
      }
      const req={action:'draft',form_id:f.id,role:role.value,answers,variants};
      const r=await api('/transaction',req);
      if(stamp!==generation)return;
      add(out,'h2',f.title+' · '+r.status);
      for(const reason of r.blockers)add(out,'p',reason);
      if(r.status!=='draft')return;
      add(out,'h3','Negotiation notes · '+label(r.role));
      for(const n of r.negotiation){
        add(out,'h3',n.issue);
        for(const [title,value] of [['Opening position',n.position],['Other party',n.counterparty],['Fallback',n.fallback],['Escalate',n.escalation]]){
          add(out,'strong',title);add(out,'p',value)
        }
      }
      for(const decision of r.decisions)add(out,'p',decision);
      add(out,'pre',r.text);
      download(out,'Save internal draft',r.text,f.id+'.txt');
      button(out,'Compare with reported execution',()=>exampleTool('execution-intake','Execution intake',
        'Draft and hash carried forward. Enter the reported executed text, register evidence, dates and declared changes. Nothing has been signed.',
        {action:'prepare',id:f.id,baseline_version:'proposal',baseline_text:r.text,baseline_sha256:r.sha256,
         executed_version:'',executed_text:'',executed_on:'',effective_on:'',as_of:'',register_id:'',register_version:'',register_statement:'',changes:[]}));
      download(out,'Save drafting inputs',pretty(req),f.id+'-request.json');
      download(out,'Save evidence record',pretty(r),f.id+'-report.json')
    });
    const reset=reportBox(body);
    body.oninput=update;update()
  }
  menu.onchange=mode.onchange=load;load()
}
async function counselScreen(){
  const sample=await api('/counsel',{action:'example'}),{modules}=await api('/jurisdiction',{action:'catalogue'});
  screen('Commercial review','Internal issue spotting only. Check every clause, governing law and source with counsel. Start with the fictional agreement or choose local documents.');
  const mode=pick(work,'Input',[['example','Fictional text · editable'],['files','My files · TXT, DOCX or supported PDF']]);
  const body=add(work,'section');
  function show(){
    body.replaceChildren();
    const local=mode.value==='files',c=sample.commercial;
    let version=0;
    const invalidate=()=>{version++;body.lastElementChild.hidden=true};
    body.oninput=invalidate;
    const role=pick(body,'Acting for',[['customer','Customer'],['supplier','Supplier']]);
    const objective=field(body,'Commercial objective',local?'':c.objective,2);
    const expected=field(body,'Required document IDs, comma separated',local?'':c.expected.join(', '));
    const scope=field(body,'Optional exact edit units, e.g. MSA:8.1','');
    const list=add(body,'div'),rows=new Set();
    function insert(d){
      const card=add(list,'fieldset'),id=field(card,'Document ID',d.id),v=field(card,'Version',d.version);
      const text=field(card,local?'File up to 700 KiB':'Source text',d.text,local?0:6);
      if(local){text.type='file';text.accept='.txt,.pdf,.docx'}
      const row={id,v,text};rows.add(row);
      button(card,'Remove document',()=>{rows.delete(row);card.remove();invalidate()})
    }
    (local?[{id:'',version:'',text:''}]:c.documents).forEach(insert);
    button(body,'Add document',()=>{insert({id:'',version:'',text:''});invalidate()});
    const scenario=field(body,'Optional GBP scenario JSON · paid, floor, claim and prior amounts',local?'':pretty(c.scenario),5);
    const asOf=field(body,'Assessment date',local?'':sample.as_of);asOf.type='date';
    const regime=pick(body,'Research route',[['','Commercial only'],...modules.map(m=>[m.id,m.id+' · '+m.scope])]);
    if(!local)regime.value='england-wales';
    const advanced=field(details(body,'Multiple regimes and source records'),'Optional questions array overrides the route above','',6);
    button(body,'Review documents',async()=>{
      const out=reset(),stamp=version,split=x=>x.value.split(',').map(s=>s.trim()).filter(Boolean);
      const req={action:'review',role:role.value,objective:objective.value,expected:split(expected)};
      if(scope.value.trim())req.scope=split(scope);
      const questions=regime.value?[{...sample.questions[0],id:regime.value}]:[];
      const payload={commercial:req,as_of:asOf.value};
      if(local)payload.files=[];else{payload.action='advise';req.documents=[]}
      for(const row of rows){
        const d={id:row.id.value,version:row.v.value};
        if(local){
          const file=row.text.files[0],content=await fileContent(file);
          payload.files.push({...d,name:file.name,content})
        }else req.documents.push({...d,text:row.text.value})
      }
      const e=scenario.value.trim(),q=advanced.value.trim();
      if(e)JSON.parse(e);if(q)JSON.parse(q);
      const instructions=JSON.stringify(req).slice(0,-1)+(e?',"scenario":'+e:'')+'}';
      delete payload.commercial;
      const data=JSON.stringify(payload).slice(0,-1)+',"commercial":'+instructions+',"questions":'+(q||JSON.stringify(questions))+'}';
      if(version!==stamp)return;
      const report=await rawReview(local?'review-files':'counsel',data);
      if(version===stamp)renderReview(out,report,'review')
    });
    const reset=reportBox(body)
  }
  mode.onchange=show;show()
}
$('counsel').onclick=()=>task(counselScreen);
$('pageCheck').onclick=()=>task(()=>exampleTool('page-check','Reconcile pages','Compare supplied native and OCR transcripts. Inspect discrepancies against the original.'));
$('transaction').onclick=()=>task(transactionScreen);
$('intake').onclick=()=>task(()=>exampleTool('execution-intake','Execution intake','Check supplied execution evidence and declared edits before replay.'));
$('monitor').onclick=()=>task(()=>exampleTool('source-monitor','Legal source changes','Compare supplied records against independently retained source and review hashes. Offline only. No law is updated.'));
$('exposure').onclick=()=>task(()=>exampleTool('exposure','Model exposure','Use integer minor units and abstract days. Verify assumptions and actual contract wording.'));
$('evaluate').onclick=()=>task(()=>{
  screen('Quality checks','Run offline synthetic regressions. Independent professional assessment and matched live comparisons remain separate.');
  for(const [mode,label] of [['pilot','Run 10 cases'],['full','Run 40 cases']])button(work,label,async()=>{
    const out=reset(),r=await api('/counsel-eval',{action:'run',mode});
    add(out,'h2',r.passed+' of '+r.total+' passed');add(out,'p',r.limitation);
    for(const x of r.results)add(out,'p',x.id+' · '+x.title+' · '+(x.passed?'Pass':pretty(x.failures)));
    download(out,'Save results',pretty(r),'checks.json')
  });
  const reset=reportBox(work)
})
"""
