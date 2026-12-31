"""Local browser tools. Use server validation for every draft, source and edit."""
JS = r"""
'use strict';
function screen(title,description){
  work.replaceChildren();add(work,'h1',title);add(work,'p',description);work.focus()
}
function pick(parent,label,options){
  const node=add(add(parent,'label',label),'select');
  for(const [value,name] of options)add(node,'option',name).value=value;
  return node
}
function download(parent,label,bytes,filename){
  button(parent,label,()=>{
    const a=document.createElement('a');a.download=filename;
    a.href=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
  })
}
function reportBox(parent){
  const out=add(parent,'section');out.tabIndex=-1;out.setAttribute('aria-live','polite');out.hidden=true;
  return ()=>{out.replaceChildren();out.hidden=false;out.focus();return out}
}
async function fileContent(f){
  if(!f||f.size>700*1024)throw Error('Choose a supported file up to 700 KiB.');
  const bytes=new Uint8Array(await f.arrayBuffer());
  let binary='';
  for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(binary)
}
function checkWord(){
  screen('Check a redline','Select three matching DOCX files up to 700 KiB each. Check both revision outcomes before handing a draft to a reviewer. This does not run desktop Word.');
  const files={};
  for(const [key,label] of [['original','Original document'],['clean','Intended clean draft'],['tracked','Tracked comparison']]){
    const input=field(work,label,'');input.type='file';input.accept='.docx';files[key]=input;
    input.onchange=()=>{work.lastElementChild.hidden=true}
  }
  button(work,'Compare all three files',async()=>{
    const out=reset(),payload={},selected=Object.entries(files).map(([key,input])=>[key,input.files[0]]);
    for(const [key,f] of selected)payload[key]=await fileContent(f);
    const report=await api('/word-check',payload);
    if(selected.some(([key,f])=>files[key].files[0]!==f))return;
    add(out,'h2',report.status==='ok'?'Supported checks matched':'Review blocked');
    add(out,'p',report.note);
    for(const reason of report.blockers)add(out,'p',reason);
    add(out,'pre',pretty(report));
    download(out,'Save comparison record',pretty(report),'word-check.json')
  });
  const reset=reportBox(work)
}
async function checkSource(){
  const sample=await api('/source-review',{action:'example'});
  screen('Review an authority','Compare supplied evidence with its review record. Start with this fictional example. Changing a source requires a fresh review. The tool never grants legal clearance.');
  const editor=field(work,'Source and review record',pretty(sample),20);
  button(work,'Check source record',async()=>{
    const out=reset(),value=editor.value;
    const response=await fetch('/api/v1/source-review',{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body:value});
    if(!response.ok)throw Error('Check JSON structure, dates and evidence fields.');
    const report=await response.json();
    if(editor.value!==value)return;
    if(!report.status)throw Error('Supply a review request.');
    add(out,'h2',report.status.replaceAll('_',' '));
    for(const reason of report.blockers)add(out,'p',reason);
    add(out,'pre',pretty(report));
    download(out,'Save source check',pretty(report),'source-check.json')
  });
  const reset=reportBox(work);editor.oninput=()=>{work.lastElementChild.hidden=true}
}
$('wordCheck').onclick=()=>task(checkWord);
$('sourceCheck').onclick=()=>task(checkSource);
async function templates(){
  const catalogue=await api('/studio',{action:'catalogue'});
  screen('Draft a contract','Start with the fictional values below. Check every field and select the negotiating position for each clause. All output requires review.');
  const forms=pick(work,'Form',catalogue.forms.map(f=>[f.id,f.id+' · '+f.title]));
  const body=add(work,'div');
  function loadForm(){
    body.replaceChildren();
    const form=catalogue.forms.find(f=>f.id===forms.value);
    const answers=form.fields.map(f=>{
      const input=field(body,f.label,f.example);
      if(f.type==='integer')input.type='number';
      if(f.type==='date')input.type='date';
      return [f,input]
    });
    const choices=add(body,'section');add(choices,'h2','Clause positions');
    const variants=form.clauses.map(id=>[id,pick(choices,catalogue.families.find(c=>c.id===id)?.title||id,
      [['balanced','Balanced'],['customer','Customer'],['supplier','Supplier']])]);
    button(body,'Prepare draft',async()=>{
      const out=reset();
      const args={action:'render',form_id:forms.value,answers:{},variants:{}};
      for(const [f,input] of answers)if(input.value.trim())args.answers[f.key]=f.type==='integer'?Number(input.value):input.value;
      for(const [id,el] of variants)args.variants[id]=el.value;
      const result=await api('/studio',args);
      add(out,'h2',result.complete?'Draft for review':'Incomplete draft');
      add(out,'p',result.review);
      for(const problem of result.blockers)add(out,'p',problem);
      if(result.complete)download(out,'Save draft text',result.text,form.id+'-draft.txt');
      download(out,'Save review record',pretty(result),form.id+'-review.json');
      add(out,'pre',result.text);out.focus()
    });
    const reset=reportBox(body);
    body.oninput=()=>{body.lastElementChild.hidden=true}
  }
  forms.onchange=loadForm;loadForm()
}
async function custom(){
  const example=await api('/custom',{action:'example'});
  screen('Custom template','Edit the fictional JSON below. Use {field} to insert a value and {ref:clause_id} to refer to a numbered clause. Conditions use a boolean or typed value. Check all numbering before use.');
  const editor=field(work,'Template and answers',pretty(example),20);
  button(work,'Compile template',async()=>{
    const out=reset();
    const res=await fetch('/api/v1/custom',{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body:editor.value});
    if(!res.ok)throw Error('Check the template, data types, unique fields and clause references.');
    const result=await res.json();
    if(!result.sha256)throw Error('Supply the template and answers.');
    add(out,'h2',result.complete?'Draft for review':'Incomplete draft');
    for(const reason of result.blockers)add(out,'p',reason);
    if(result.complete)download(out,'Download text',result.text,'custom-draft.txt');
    download(out,'Save template and answers',editor.value,'custom.json');
    download(out,'Save compilation record',pretty(result),'custom-review.json');
    add(out,'pre',result.text)
  });
  const reset=reportBox(work);editor.oninput=()=>{work.lastElementChild.hidden=true}
}
$('custom').onclick=()=>task(custom);
async function positions(){
  const catalogue=await api('/studio',{action:'catalogue'});
  screen('Negotiation library','Compare both parties’ positions. The examples do not establish authority, legal requirements or market practice.');
  const menu=pick(work,'Clause family',catalogue.families.map(c=>[c.id,c.title]));
  const output=add(work,'div');
  async function show(){
    output.replaceChildren();
    const pair=await Promise.all(['customer','supplier'].map(role=>api('/studio',{action:'options',clause_id:menu.value,role})));
    for(const [index,data] of pair.entries()){
      const card=add(output,'section');add(card,'h2',index?'Supplier':'Customer');
      for(const key of ['wording','preferred','acceptable','fallback','walk_away','rationale','condition','concession_sought','dependencies']){
        add(card,'strong',key.replaceAll('_',' ').toUpperCase());
        add(card,'p',Array.isArray(data[key])?data[key].join(', '):data[key])
      }
      download(card,'Save position',pretty(data),menu.value+(index?'-supplier':'-customer')+'.json')
    }
  }
  menu.onchange=()=>task(show);await show()
}
async function laws(){
  const {modules}=await api('/jurisdiction',{action:'catalogue'});
  screen('Jurisdiction checks','Choose each potentially relevant regime separately. These research notes cannot establish applicable law or give clearance.');
  const menu=pick(work,'Regime',modules.map(m=>[m.id,m.id.replaceAll('-',' ')+' · '+m.scope]));
  const body=add(work,'div');
  function show(){
    body.replaceChildren();
    const m=modules.find(x=>x.id===menu.value);
    add(body,'h2',m.question);
    add(body,'p',m.kind.toUpperCase()+' · '+m.pinpoint);
    add(body,'p',m.url);if(m.historical_text)add(body,'p',m.historical_text);
    add(body,'p',m.note);add(body,'strong',m.instruction);
    const answer=pick(body,'Applicability on available evidence',['unknown','yes','no','contested'].map(x=>[x,x]));
    const evidence=field(body,'Evidence and locator','',3);
    const when=field(body,'Relevant event date','');when.type='date';
    const transaction=pick(body,'Transaction',['unknown','new','existing','amendment'].map(x=>[x,x]));
    const snapshots=details(body,'Compare two supplied authority texts');
    const before=field(snapshots,'Earlier source text','',4),after=field(snapshots,'Later source text','',4);
    button(body,'Check research gaps',async()=>{
      const out=reset();
      const req={id:m.id,answer:answer.value,evidence:evidence.value,date:when.value,transaction:transaction.value};
      if(before.value||after.value)Object.assign(req,{before:before.value,after:after.value});
      const result=await api('/jurisdiction',req);
      add(out,'h2',result.decision.replaceAll('_',' '));
      add(out,'p','Date check · '+result.transition.replaceAll('_',' '));
      if(result.source_change)add(out,'p','Source comparison · '+result.source_change.event.replaceAll('_',' '));
      add(out,'p','Candidate clauses for review · '+(result.impact.candidate_clauses.join(', ')||'No matching family'));
      add(out,'p','Candidate forms · '+(result.impact.candidate_forms.join(', ')||'No matching form'));
      for(const reason of result.blockers)add(out,'p',reason);
      download(out,'Save research record',pretty(result),m.id+'-research.json')
    });
    const reset=reportBox(body);body.oninput=()=>{body.lastElementChild.hidden=true}
  }
  menu.onchange=show;show()
}
async function pack(){
  const example=await api('/pack',{action:'example'});
  screen('Review a document pack','Check the expected document list, order of precedence, shared terms and clause choices. Only registered forms within one fictional transaction are supported.');
  const editor=field(work,'Pack request · highest priority first',pretty(example),18);
  button(work,'Check all documents',async()=>{
    const out=reset();
    const res=await fetch('/api/v1/pack',{method:'POST',headers:{'X-Workspace-Token':token,'Content-Type':'application/json'},body:editor.value});
    if(!res.ok)throw Error('Check form IDs, precedence, answers and JSON syntax.');
    const result=await res.json();
    if(!result.snapshot_sha256)throw Error('Supply a pack review request.');
    add(out,'h2',result.complete?'Draft pack for review':'Consolidation blocked');
    add(out,'p',result.limitations);
    add(out,'small','Snapshot · '+result.snapshot_sha256);
    for(const item of result.findings){
      const d=details(out,item.severity+' · '+item.message);
      d.open=item.severity==='blocker';add(d,'p',item.decision);
      for(const ev of item.evidence)add(d,'p',ev.form_id+' · '+(ev.number||'document')+' · '+(ev.quote||'Missing'))
    }
    add(details(out,'Coverage · '+result.coverage.length+' entries'),'pre',pretty(result.coverage));
    add(details(out,'Dependencies'),'pre',pretty(result.dependencies));
    if(result.complete)download(out,'Download consolidated draft',result.text,'pack.txt');
    download(out,'Save pack review',pretty(result),'pack-review.json');
    download(out,'Save pack request',editor.value,'pack.json')
  });
  const reset=reportBox(work);editor.oninput=()=>{work.lastElementChild.hidden=true}
}
$('pack').onclick=()=>task(pack);
function documents(option=null){
  screen('Verify and edit','Use a fictional TXT, DOCX or text PDF up to 700 KiB. Files are processed locally and are not saved in matter history. PDF is read only.');
  if(option){
    add(work,'h2',option.title+' · '+option.role);
    add(work,'p','Inspect the source, select one paragraph or line and stage the alternative. Reconcile all existing duties before previewing.');
    add(work,'pre',option.wording)
  }
  const file=field(work,'Source file','');file.type='file';file.accept='.txt,.docx,.pdf';
  const body=add(work,'div');
  file.onchange=()=>body.replaceChildren();
  button(file.parentElement.parentElement,'Inspect document',async()=>{
    body.replaceChildren();
    const f=file.files[0];
    const content=await fileContent(f);
    const source={name:f.name,content};
    const doc=await api('/document',source);
    if(file.files[0]!==f)return;
    add(body,'p',doc.note);add(body,'small','SHA-256 · '+doc.sha256);
    for(const blocker of doc.blockers)add(body,'strong',blocker);
    download(body,'Save inventory',pretty(doc),'inventory.json');
    const units=details(body,'Source inventory · '+doc.units.length+' units');units.open=true;
    for(const u of doc.units){add(units,'strong',u.locator);add(units,'pre',u.text)}
    const locator=pick(body,'Limit to one location',[['','Entire document'],...doc.units.map(u=>[u.locator,u.locator])]);
    const quote=field(body,'Exact quotation (up to 500 characters)','',3);
    const replacement=doc.format==='pdf'?null:field(body,'Replacement for one exact occurrence','',3);
    if(option&&replacement){
      button(body,'Stage clause at selected location',()=>{
        const u=doc.units.find(x=>x.locator===locator.value);
        if(!u||!u.text.trim()||u.text.length>500)throw Error('Select one nonblank location up to 500 characters.');
        const prefix=u.text.match(/^(?:[0-9]+(?:\.[0-9]+)*[.)]? +)/);
        quote.value=u.text;replacement.value=(prefix?prefix[0]:'')+option.wording;
        body.lastElementChild.hidden=true
      })
    }
    const queue=[];
    let pending;
    function redraw(){
      pending.replaceChildren();
      queue.forEach((item,i)=>{
        add(pending,'p',item.locator+' · '+item.quote+' → '+item.replacement);
        button(pending,'Remove edit '+(i+1),()=>{queue.splice(i,1);redraw()})
      });
      body.lastElementChild.hidden=true
    }
    async function check(edit,batch=false){
      const out=reset();
      if(!batch&&!quote.value.trim())throw Error('Supply a quotation.');
      if(batch&&!queue.length)throw Error('Queue at least one edit first.');
      const req={...source,sha256:doc.sha256,quote:quote.value};
      if(locator.value)req.locator=locator.value;
      if(edit)req.replacement=replacement.value;
      const result=await api('/document',batch?{...source,sha256:doc.sha256,edits:queue}:req);
      if(batch)add(out,'pre',pretty(result.edit_checks));
      add(out,'h2',result.quote_status.replaceAll('_',' '));
      add(out,'p',result.matches.join(', '));
      for(const blocker of result.blockers)add(out,'p',blocker);
      if(result.word_check)add(details(out,'Redline verification · '+result.word_check.status),'pre',pretty(result.word_check));
      if(result.comparison)add(out,'pre',pretty(result.comparison.changes));
      const decode=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0));
      if(result.clean)download(out,'Download clean copy',decode(result.clean),'draft.'+doc.format);
      if(result.redline)download(out,'Download tracked Word copy',decode(result.redline),'tracked.docx');
      download(out,'Save verification record',pretty({...result,clean:undefined,redline:undefined}),'evidence.json')
    }
    button(body,'Verify quotation',()=>check(false));
    if(replacement){
      button(body,'Preview replacement',()=>check(true));
      add(body,'h2','Batch changes');
      add(body,'p','Select one location per edit. All quotations refer to the original. Preview the queue separately from a single replacement.');
      button(body,'Queue current edit',()=>{
        if(queue.length>=32||!locator.value||!quote.value.trim()||!replacement.value.trim())throw Error('Select a location and supply both texts. Maximum 32 edits.');
        queue.push({locator:locator.value,quote:quote.value,replacement:replacement.value});
        quote.value='';replacement.value='';redraw()
      });
      pending=add(body,'div');
      button(body,'Preview queued edits',()=>check(true,true))
    }
    const reset=reportBox(body);body.oninput=()=>{body.lastElementChild.hidden=true}
  });
  work.append(body)
}
$('templates').onclick=()=>task(templates);
$('positions').onclick=()=>task(positions);
$('laws').onclick=()=>task(laws);
$('documents').onclick=()=>task(documents);
"""
