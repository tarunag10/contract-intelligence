const $=id=>document.getElementById(id), view=$('view'), states=new Map();
function el(parent,tag,text='',cls=''){
  const element=document.createElement(tag);
  element.textContent=text;element.className=cls;parent.append(element);return element
}
function select(parent,title,items){
  const node=el(el(parent,'label',title),'select');
  for(const [id,name] of items)el(node,'option',name).value=id;
  return node
}
function button(parent,text,fn){
  const b=el(parent,'button',text);b.onclick=fn;return b
}
function split(title){
  el(view,'h1',title);
  const grid=el(view,'div','','split');
  return [el(grid,'aside'),el(grid,'article')]
}
function save(name,value,type='text/plain;charset=utf-8'){
  const link=el(document.body,'a');
  link.href=URL.createObjectURL(new Blob([value],{type}));link.download=name;link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
function disclosure(parent,name){
  const d=el(parent,'details');el(d,'summary',name);return d
}
const positions=library.positions;
let chosen=0;
function readRequest(raw){
  const data=JSON.parse(raw);
  // Limit import to the portable writer's output. Ambiguous duplicate keys never round-trip.
  if(JSON.stringify(data,null,2)!==raw.replace(/\r\n/g,'\n').trim()||data.action!=='render'||
     Object.keys(data).sort().join()!=='action,answers,form_id,variants')throw Error();
  const index=library.forms.findIndex(f=>f.id===data.form_id),form=library.forms[index];
  if(!form||Object.keys(data.answers).sort().join()!==form.fields.map(f=>f.key).sort().join()||
     Object.keys(data.variants).sort().join()!==[...form.clauses].sort().join())throw Error();
  for(const field of form.fields){
    const v=data.answers[field.key];
    if(field.type==='integer'){
      if(!Number.isInteger(v)||v<1||v>field.limit)throw Error()
    }else{
      if(typeof v!=='string'||v.trim()!==v||v.length>field.limit||/[{}<>\[\]\p{C}]/u.test(v)||!/[\p{L}\p{N}]/u.test(v))throw Error();
      if(field.type==='date'&&(!/^\d{4}-\d\d-\d\d$/.test(v)||v.startsWith('0000')||new Date(v).toISOString().slice(0,10)!==v))throw Error()
    }
  }
  for(const value of Object.values(data.variants))if(!['customer','balanced','supplier'].includes(value))throw Error();
  return {index,answers:data.answers,variants:data.variants}
}
function importPanel(side){
  const box=disclosure(side,'Reopen a saved request');
  el(box,'p','Choose a JSON file saved by this browser edition. Review differences before replacing your answers for that form.');
  const file=el(el(box,'label','Saved studio request'),'input');
  file.type='file';file.accept='.json';
  const results=el(box,'div');results.setAttribute('role','status');
  file.onchange=async()=>{
    results.replaceChildren();
    const current=file.files[0];if(!current)return;
    try{
      if(current.size>65536)throw Error();
      const data=readRequest(new TextDecoder('utf-8',{fatal:true}).decode(await current.arrayBuffer()));
      if(current!==file.files[0])return;
      const f=library.forms[data.index],last=states.get(data.index)||{answers:f.example,variants:{}};
      const baseline=JSON.stringify(last);
      el(results,'h3',f.title);
      el(results,'small',states.has(data.index)?'Compared with answers in this tab':'Compared with the fictional example');
      let count=0;
      function difference(name,a,b){
        if(a===b)return;
        count++;const row=el(results,'p',name+' · ');el(row,'del',String(a));row.append(' → ');el(row,'ins',String(b))
      }
      for(const field of f.fields)difference(field.label,last.answers[field.key],data.answers[field.key]);
      for(const id of f.clauses)difference(positions[id].title,last.variants[id]||'balanced',data.variants[id]);
      el(results,'p',count+(count===1?' difference':' differences'));
      button(results,'Load these answers',()=>{
        if(baseline!==JSON.stringify(states.get(data.index)||{answers:f.example,variants:{}})){
          results.textContent='Your answers changed. Select the file again to compare.';file.value='';return
        }
        states.set(data.index,{answers:data.answers,variants:data.variants});chosen=data.index;openTab('draft')
      })
    }catch{
      if(current===file.files[0])results.textContent='Cannot read this request. Use the original JSON saved by this browser edition.'
    }
  }
}
function draft(){
  const [side,out]=split('Draft a contract');
  importPanel(side);
  const menu=select(side,'Choose a form',library.forms.map((f,i)=>[i,f.id+' · '+f.title]));
  menu.value=chosen;
  menu.onchange=()=>{chosen=Number(menu.value);openTab('draft')};
  const f=library.forms[chosen];
  if(!states.has(chosen))states.set(chosen,{answers:{...f.example},variants:{}});
  const state=states.get(chosen),inputs={},variants={};
  el(side,'p','Forms start with fictional examples. Review each value and each clause position.');
  for(const field of f.fields){
    const input=el(el(side,'label',field.label),'input');
    input.type=field.type==='integer'?'number':field.type;
    if(input.type==='number'){input.min=1;input.max=field.limit;input.step=1}
    else input.maxLength=field.limit;
    input.required=true;input.value=state.answers[field.key];inputs[field.key]=input
  }
  const chooser=disclosure(side,'Clause positions · '+f.clauses.length);
  for(const id of f.clauses){
    const menu=select(chooser,positions[id].title,[['balanced','Balanced'],['customer','Customer'],['supplier','Supplier']]);
    menu.value=state.variants[id]||'balanced';variants[id]=menu
  }
  button(side,'Reset this example',()=>{states.delete(chosen);openTab('draft')});
  el(out,'div','For professional review','tag');
  const status=el(out,'p','','note');status.setAttribute('role','status');
  const paper=el(out,'pre');paper.id='paper';paper.tabIndex=0;
  const download=button(out,'Download draft',()=>save(f.id+'-draft.txt',paper.textContent));
  const request=button(out,'Save studio request',()=>save(f.id+'.json',JSON.stringify({action:'render',form_id:f.id,...state},null,2)));
  const print=button(out,'Print / PDF',()=>window.print());
  function render(){
    const values={},issues=[];
    for(const field of f.fields){
      const key=field.key,input=inputs[key],value=input.value.trim(),integer=field.type==='integer';
      const valid=value&&input.checkValidity()&&!/[{}<>\[\]\p{C}]/u.test(value)&&/[\p{L}\p{N}]/u.test(value)
        &&(!integer||/^[0-9]+$/.test(value))&&(field.type!=='date'||/^\d{4}-\d\d-\d\d$/.test(value));
      if(!valid){issues.push(field.label);values[key]='['+key+']';state.answers[key]=value;continue}
      state.answers[key]=integer?Number(value):value;
      values[key]=!integer?value:key==='uptime'?(Number(value)/100).toFixed(2):Number(value).toLocaleString('en-GB')
    }
    const normal=s=>s.toLowerCase().replace(/\s+/g,' ');
    if(normal(values.customer)===normal(values.supplier))issues.push('Choose distinct parties');
    for(const key of ['delivery','end'])if(values[key]&&values[key]<values.start)issues.push(key+' precedes start');
    const lines=f.parts.map(s=>s.replace(/\{([a-z_]+)\}/g,(_,k)=>values[k]));
    for(const id of f.clauses){state.variants[id]=variants[id].value;lines.push(positions[id][state.variants[id]])}
    const scroll=paper.scrollTop;
    paper.textContent=[f.title,...lines.map((line,i)=>(i+1)+'. '+line)].join('\n\n');paper.scrollTop=scroll;
    status.textContent=issues.length?'Check these inputs · '+issues.join(' / '):f.review;
    download.disabled=request.disabled=print.disabled=!!issues.length
  }
  side.oninput=render;render()
}
let active='PB-LIAB-CAP';
function compare(){
  const [side,out]=split('Compare negotiating positions');
  const menu=select(side,'Clause family',Object.entries(positions).map(([id,row])=>[id,row.title]));menu.value=active;
  menu.onchange=()=>{active=menu.value;openTab('compare')};
  const row=positions[active];el(side,'p',row.condition,'note');el(side,'h3','Read together');
  for(const dep of row.dependencies)button(side,positions[dep].title,()=>{active=dep;openTab('compare')});
  el(out,'h2',row.title);
  for(const role of ['customer','balanced','supplier']){
    el(out,'div',role,'tag');el(out,'pre',row[role]);
    if(role!=='balanced')el(out,'p','Ask for '+row.asks[role]+'. Check the authority to concede.','note')
  }
  button(out,'Save comparison',()=>save(active+'.txt',out.querySelector('h2').textContent+'\n\n'+['customer','balanced','supplier'].map(k=>k+'\n'+row[k]+(row.asks[k]?'\nAsk for '+row.asks[k]:'')).join('\n\n')))
}
let regime=0;
function research(){
  const [side,out]=split('Research issues');
  const menu=select(side,'Legal regime',library.law.map((m,i)=>[i,m.id.replaceAll('-',' ')]));menu.value=regime;
  menu.onchange=()=>{regime=Number(menu.value);openTab('research')};
  const m=library.law[regime];
  el(side,'p','Limited research notes. Check current legislation, status, scope, exceptions and local advice independently.','note');
  el(out,'div',m.kind+' · independent review pending','tag');el(out,'h2',m.scope);
  el(out,'h3',m.question);el(out,'p',m.note);el(out,'p',m.instruction,'note');el(out,'strong',m.pinpoint);
  el(out,'p',m.url);if(m.historical_text)el(out,'p',m.historical_text)
}
const editState=['1. The Customer shall pay undisputed invoices within 30 days.\n2. The Supplier shall provide an itemised invoice.','30 days','45 days'];
function edit(){
  const [side,out]=split('Check a text replacement');
  el(side,'p','Paste plain text. Choose a unique exact phrase. For native tracked changes use the Python workspace.');
  const fields=['Original wording','Exact phrase','Proposed wording'].map((name,i)=>{
    const t=el(el(side,'label',name),'textarea');t.rows=i?2:8;t.value=editState[i];t.maxLength=i?2000:200000;return t
  });
  function check(){
    fields.forEach((t,i)=>editState[i]=t.value);
    const [src,q,r]=editState,at=src.indexOf(q);out.replaceChildren();
    if(!q.trim()||at<0||at!==src.lastIndexOf(q)||!r.trim()||q===r){
      el(out,'p','Enter one unique exact quotation and different, non-empty wording.','note');return
    }
    const before=src.slice(0,at),after=src.slice(at+q.length);
    el(out,'h2','Line '+before.split('\n').length+' · One occurrence');
    const diff=el(out,'pre',before);el(diff,'del',q);el(diff,'ins',r);diff.append(after);
    el(out,'p','Removed · '+q);el(out,'p','Inserted · '+r);
    button(out,'Download revised text',()=>save('revised.txt',before+r+after))
  }
  side.oninput=check;check()
}
const tabs={draft,agreement,compare,edit,research};
function openTab(key){
  for(const id of Object.keys(tabs))$(id).setAttribute('aria-pressed',String(id===key));
  view.replaceChildren();tabs[key]()
}
for(const id of Object.keys(tabs))$(id).onclick=()=>openTab(id);
openTab('draft');$('message').textContent='';
