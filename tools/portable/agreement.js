// Casefold exceptions relative to per-code-point lowercasing (Unicode 15.0.0).
// Frozen to keep the build independent of the Python runtime Unicode tables.
const casefoldExceptions={"\u00b5":"\u03bc","\u00df":"ss","\u0149":"\u02bcn","\u017f":"s","\u01f0":"j\u030c","\u0345":"\u03b9","\u0390":"\u03b9\u0308\u0301","\u03b0":"\u03c5\u0308\u0301","\u03c2":"\u03c3","\u03d0":"\u03b2","\u03d1":"\u03b8","\u03d5":"\u03c6","\u03d6":"\u03c0","\u03f0":"\u03ba","\u03f1":"\u03c1","\u03f5":"\u03b5","\u0587":"\u0565\u0582","\u13a0":"\u13a0","\u13a1":"\u13a1","\u13a2":"\u13a2","\u13a3":"\u13a3","\u13a4":"\u13a4","\u13a5":"\u13a5","\u13a6":"\u13a6","\u13a7":"\u13a7","\u13a8":"\u13a8","\u13a9":"\u13a9","\u13aa":"\u13aa","\u13ab":"\u13ab","\u13ac":"\u13ac","\u13ad":"\u13ad","\u13ae":"\u13ae","\u13af":"\u13af","\u13b0":"\u13b0","\u13b1":"\u13b1","\u13b2":"\u13b2","\u13b3":"\u13b3","\u13b4":"\u13b4","\u13b5":"\u13b5","\u13b6":"\u13b6","\u13b7":"\u13b7","\u13b8":"\u13b8","\u13b9":"\u13b9","\u13ba":"\u13ba","\u13bb":"\u13bb","\u13bc":"\u13bc","\u13bd":"\u13bd","\u13be":"\u13be","\u13bf":"\u13bf","\u13c0":"\u13c0","\u13c1":"\u13c1","\u13c2":"\u13c2","\u13c3":"\u13c3","\u13c4":"\u13c4","\u13c5":"\u13c5","\u13c6":"\u13c6","\u13c7":"\u13c7","\u13c8":"\u13c8","\u13c9":"\u13c9","\u13ca":"\u13ca","\u13cb":"\u13cb","\u13cc":"\u13cc","\u13cd":"\u13cd","\u13ce":"\u13ce","\u13cf":"\u13cf","\u13d0":"\u13d0","\u13d1":"\u13d1","\u13d2":"\u13d2","\u13d3":"\u13d3","\u13d4":"\u13d4","\u13d5":"\u13d5","\u13d6":"\u13d6","\u13d7":"\u13d7","\u13d8":"\u13d8","\u13d9":"\u13d9","\u13da":"\u13da","\u13db":"\u13db","\u13dc":"\u13dc","\u13dd":"\u13dd","\u13de":"\u13de","\u13df":"\u13df","\u13e0":"\u13e0","\u13e1":"\u13e1","\u13e2":"\u13e2","\u13e3":"\u13e3","\u13e4":"\u13e4","\u13e5":"\u13e5","\u13e6":"\u13e6","\u13e7":"\u13e7","\u13e8":"\u13e8","\u13e9":"\u13e9","\u13ea":"\u13ea","\u13eb":"\u13eb","\u13ec":"\u13ec","\u13ed":"\u13ed","\u13ee":"\u13ee","\u13ef":"\u13ef","\u13f0":"\u13f0","\u13f1":"\u13f1","\u13f2":"\u13f2","\u13f3":"\u13f3","\u13f4":"\u13f4","\u13f5":"\u13f5","\u13f8":"\u13f0","\u13f9":"\u13f1","\u13fa":"\u13f2","\u13fb":"\u13f3","\u13fc":"\u13f4","\u13fd":"\u13f5","\u1c80":"\u0432","\u1c81":"\u0434","\u1c82":"\u043e","\u1c83":"\u0441","\u1c84":"\u0442","\u1c85":"\u0442","\u1c86":"\u044a","\u1c87":"\u0463","\u1c88":"\ua64b","\u1e96":"h\u0331","\u1e97":"t\u0308","\u1e98":"w\u030a","\u1e99":"y\u030a","\u1e9a":"a\u02be","\u1e9b":"\u1e61","\u1e9e":"ss","\u1f50":"\u03c5\u0313","\u1f52":"\u03c5\u0313\u0300","\u1f54":"\u03c5\u0313\u0301","\u1f56":"\u03c5\u0313\u0342","\u1f80":"\u1f00\u03b9","\u1f81":"\u1f01\u03b9","\u1f82":"\u1f02\u03b9","\u1f83":"\u1f03\u03b9","\u1f84":"\u1f04\u03b9","\u1f85":"\u1f05\u03b9","\u1f86":"\u1f06\u03b9","\u1f87":"\u1f07\u03b9","\u1f88":"\u1f00\u03b9","\u1f89":"\u1f01\u03b9","\u1f8a":"\u1f02\u03b9","\u1f8b":"\u1f03\u03b9","\u1f8c":"\u1f04\u03b9","\u1f8d":"\u1f05\u03b9","\u1f8e":"\u1f06\u03b9","\u1f8f":"\u1f07\u03b9","\u1f90":"\u1f20\u03b9","\u1f91":"\u1f21\u03b9","\u1f92":"\u1f22\u03b9","\u1f93":"\u1f23\u03b9","\u1f94":"\u1f24\u03b9","\u1f95":"\u1f25\u03b9","\u1f96":"\u1f26\u03b9","\u1f97":"\u1f27\u03b9","\u1f98":"\u1f20\u03b9","\u1f99":"\u1f21\u03b9","\u1f9a":"\u1f22\u03b9","\u1f9b":"\u1f23\u03b9","\u1f9c":"\u1f24\u03b9","\u1f9d":"\u1f25\u03b9","\u1f9e":"\u1f26\u03b9","\u1f9f":"\u1f27\u03b9","\u1fa0":"\u1f60\u03b9","\u1fa1":"\u1f61\u03b9","\u1fa2":"\u1f62\u03b9","\u1fa3":"\u1f63\u03b9","\u1fa4":"\u1f64\u03b9","\u1fa5":"\u1f65\u03b9","\u1fa6":"\u1f66\u03b9","\u1fa7":"\u1f67\u03b9","\u1fa8":"\u1f60\u03b9","\u1fa9":"\u1f61\u03b9","\u1faa":"\u1f62\u03b9","\u1fab":"\u1f63\u03b9","\u1fac":"\u1f64\u03b9","\u1fad":"\u1f65\u03b9","\u1fae":"\u1f66\u03b9","\u1faf":"\u1f67\u03b9","\u1fb2":"\u1f70\u03b9","\u1fb3":"\u03b1\u03b9","\u1fb4":"\u03ac\u03b9","\u1fb6":"\u03b1\u0342","\u1fb7":"\u03b1\u0342\u03b9","\u1fbc":"\u03b1\u03b9","\u1fbe":"\u03b9","\u1fc2":"\u1f74\u03b9","\u1fc3":"\u03b7\u03b9","\u1fc4":"\u03ae\u03b9","\u1fc6":"\u03b7\u0342","\u1fc7":"\u03b7\u0342\u03b9","\u1fcc":"\u03b7\u03b9","\u1fd2":"\u03b9\u0308\u0300","\u1fd3":"\u03b9\u0308\u0301","\u1fd6":"\u03b9\u0342","\u1fd7":"\u03b9\u0308\u0342","\u1fe2":"\u03c5\u0308\u0300","\u1fe3":"\u03c5\u0308\u0301","\u1fe4":"\u03c1\u0313","\u1fe6":"\u03c5\u0342","\u1fe7":"\u03c5\u0308\u0342","\u1ff2":"\u1f7c\u03b9","\u1ff3":"\u03c9\u03b9","\u1ff4":"\u03ce\u03b9","\u1ff6":"\u03c9\u0342","\u1ff7":"\u03c9\u0342\u03b9","\u1ffc":"\u03c9\u03b9","\uab70":"\u13a0","\uab71":"\u13a1","\uab72":"\u13a2","\uab73":"\u13a3","\uab74":"\u13a4","\uab75":"\u13a5","\uab76":"\u13a6","\uab77":"\u13a7","\uab78":"\u13a8","\uab79":"\u13a9","\uab7a":"\u13aa","\uab7b":"\u13ab","\uab7c":"\u13ac","\uab7d":"\u13ad","\uab7e":"\u13ae","\uab7f":"\u13af","\uab80":"\u13b0","\uab81":"\u13b1","\uab82":"\u13b2","\uab83":"\u13b3","\uab84":"\u13b4","\uab85":"\u13b5","\uab86":"\u13b6","\uab87":"\u13b7","\uab88":"\u13b8","\uab89":"\u13b9","\uab8a":"\u13ba","\uab8b":"\u13bb","\uab8c":"\u13bc","\uab8d":"\u13bd","\uab8e":"\u13be","\uab8f":"\u13bf","\uab90":"\u13c0","\uab91":"\u13c1","\uab92":"\u13c2","\uab93":"\u13c3","\uab94":"\u13c4","\uab95":"\u13c5","\uab96":"\u13c6","\uab97":"\u13c7","\uab98":"\u13c8","\uab99":"\u13c9","\uab9a":"\u13ca","\uab9b":"\u13cb","\uab9c":"\u13cc","\uab9d":"\u13cd","\uab9e":"\u13ce","\uab9f":"\u13cf","\uaba0":"\u13d0","\uaba1":"\u13d1","\uaba2":"\u13d2","\uaba3":"\u13d3","\uaba4":"\u13d4","\uaba5":"\u13d5","\uaba6":"\u13d6","\uaba7":"\u13d7","\uaba8":"\u13d8","\uaba9":"\u13d9","\uabaa":"\u13da","\uabab":"\u13db","\uabac":"\u13dc","\uabad":"\u13dd","\uabae":"\u13de","\uabaf":"\u13df","\uabb0":"\u13e0","\uabb1":"\u13e1","\uabb2":"\u13e2","\uabb3":"\u13e3","\uabb4":"\u13e4","\uabb5":"\u13e5","\uabb6":"\u13e6","\uabb7":"\u13e7","\uabb8":"\u13e8","\uabb9":"\u13e9","\uabba":"\u13ea","\uabbb":"\u13eb","\uabbc":"\u13ec","\uabbd":"\u13ed","\uabbe":"\u13ee","\uabbf":"\u13ef","\ufb00":"ff","\ufb01":"fi","\ufb02":"fl","\ufb03":"ffi","\ufb04":"ffl","\ufb05":"st","\ufb06":"st","\ufb13":"\u0574\u0576","\ufb14":"\u0574\u0565","\ufb15":"\u0574\u056b","\ufb16":"\u057e\u0576","\ufb17":"\u0574\u056d"};

// This file only interprets trusted build-time catalogue data; requests cannot supply rules.
const agreements=library.agreements;
const own=(obj,key)=>Object.prototype.hasOwnProperty.call(obj,key);
const record=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
const keysMatch=(value,keys)=>record(value)&&Object.keys(value).length===keys.length&&keys.every(k=>own(value,k));
function identity(value){
  return Array.from(value.normalize('NFKC'),c=>casefoldExceptions[c]??c.toLowerCase()).join('').trim().replace(/\s+/gu,' ')
}
function dateValid(value){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(value)||value.startsWith('0000'))return false;
  const parsed=new Date(value+'T00:00:00Z');
  return Number.isFinite(parsed.getTime())&&parsed.toISOString().slice(0,10)===value
}
function agreementFieldValid(field,value){
  if(field.type==='integer')return Number.isSafeInteger(value)&&value>0&&value<=agreements.max_integer;
  return typeof value==='string'&&Array.from(value).length<=agreements.max_text&&value.trim()===value
    &&!/[{}\[\]]|_{3,}/u.test(value)
    &&!/[\p{C}\p{Z}]/u.test(value.replaceAll(' ',''))
    &&!agreements.placeholders.includes(identity(value))
    &&(field.type!=='date'||dateValid(value))
}
function evaluateAgreement(expr,answers){
  if(typeof expr==='string'){
    if(!own(answers,expr))throw Error('Unknown rule field');
    const v=answers[expr];return typeof v==='number'?BigInt(v):v
  }
  if(typeof expr==='number')return BigInt(expr);
  const [op,...args]=expr;
  if(op==='present')return own(answers,args[0])&&evaluateAgreement(args[1],answers);
  if(op==='or')return args.some(a=>evaluateAgreement(a,answers));
  const [a,b]=args.map(arg=>evaluateAgreement(arg,answers));
  switch(op){
    case 'not_currency':return !/^[A-Z]{3}$/.test(a);
    case 'same_identity':return identity(a)===identity(b);
    case 'day':return BigInt(a.slice(8));
    case 'days':return BigInt((Date.parse(a+'T00:00:00Z')-Date.parse(b+'T00:00:00Z'))/86400000);
    case 'add':return a+b;
    case 'mul':return a*b; // Exact multiplication, even above Number.MAX_SAFE_INTEGER.
    case 'lt':return a<b;
    case 'le':return a<=b;
    case 'gt':return a>b;
    case 'ge':return a>=b;
    case 'ne':return a!==b;
    default:throw Error('Unknown catalogue rule: '+op)
  }
}
function compileAgreement(req){
  if(!keysMatch(req,['action','form_id','role','answers','variants'])||req.action!=='draft')throw Error('Invalid agreement request');
  const f=agreements.forms.find(form=>form.id===req.form_id);
  if(!f||!f.roles.includes(req.role)||!record(req.answers)||!record(req.variants)
    ||Object.keys(req.answers).some(k=>!f.fields.some(field=>field.id===k))
    ||Object.keys(req.variants).some(k=>!f.options.some(opt=>opt.id===k)))throw Error('Unknown agreement, role, answer or option');
  const {answers,variants}=req, blockers=[];
  for(const field of f.fields)if(!agreementFieldValid(field,answers[field.id]))blockers.push('Check '+field.label+' ('+field.type+')');
  for(const option of f.options)if(!option.choices.includes(variants[option.id]))blockers.push('Choose '+option.label);
  for(const rules of [agreements.general_rules,f.rules]){
    if(blockers.length)break;
    for(const [expr,message] of rules)if(evaluateAgreement(expr,answers))blockers.push(message)
  }
  const result={status:'blocked',readiness:'BLOCKED_OR_PROVISIONAL',blockers,form_id:f.id,title:f.title,role:req.role,
    text:'',sections:[],version:agreements.version,legal_approval:false,execution_authorised:false,
    draft_only:true,human_approval_required:true,external_action_authorised:false};
  if(blockers.length)return result;
  const format=(template,values)=>template.replace(/\{([a-z_]+)\}/g,(_,key)=>{
    if(!own(values,key))throw Error('Unknown catalogue placeholder');
    return String(values[key])
  });
  const values={...answers};
  for(const opt of f.options)values[opt.id]=format(f.choice_text[opt.id][variants[opt.id]],answers);
  const sections=f.sections.map(section=>({...section,heading:format(section.heading,values),body:format(section.body,values)}));
  const first=req.role===f.roles[0];
  const negotiation=f.positions.map(([issue,a,b,fallback,escalation])=>({issue,position:first?a:b,counterparty:first?b:a,fallback,escalation}));
  const decisions=[...f.decisions];
  if(identity(answers.law)!==identity(answers.forum))decisions.push(agreements.different_law);
  return {...result,status:'draft',readiness:'DRAFT_FOR_SOLICITOR_REVIEW',sections,
    text:f.title+'\n\n'+sections.map(s=>s.heading+'\n'+s.body).join('\n\n'),negotiation,decisions}
}

// A bounded reader for the request shape (objects, strings and integers only).
// JSON.parse alone silently accepts duplicate keys, which can hide an election.
function strictRequest(raw){
  let at=0;
  const ws=()=>{while(at<raw.length&&/[ \t\r\n]/.test(raw[at]))at++};
  const str=()=>{
    const token=/"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"/y;
    token.lastIndex=at;const match=token.exec(raw);if(!match)throw Error('Invalid string');
    at=token.lastIndex;return JSON.parse(match[0])
  };
  function value(depth){
    ws();if(raw[at]==='"')return str();
    if(raw[at]==='{'){
      if(depth>=2)throw Error('Unexpected nested object');
      at++;ws();const obj=Object.create(null);
      if(raw[at]==='}'){at++;return obj}
      while(true){
        ws();const key=str();ws();
        if(own(obj,key)||raw[at++]!==':')throw Error('Duplicate key or invalid object');
        obj[key]=value(depth+1);ws();
        const next=raw[at++];if(next==='}')return obj;if(next!==',')throw Error('Invalid object')
      }
    }
    const token=/-?(?:0|[1-9][0-9]*)/y;token.lastIndex=at;const match=token.exec(raw);
    if(!match)throw Error('Expected integer');at=token.lastIndex;
    const n=Number(match[0]);if(!Number.isSafeInteger(n))throw Error('Integer out of range');return n
  }
  const request=value(0);ws();if(at!==raw.length)throw Error('Unexpected trailing input');return request
}
function readAgreementRequest(raw){
  const req=strictRequest(raw), result=compileAgreement(req),f=agreements.forms.find(f=>f.id===req.form_id);
  if(result.blockers.length||!keysMatch(req.answers,f.fields.map(x=>x.id))
      ||!keysMatch(req.variants,f.options.map(x=>x.id)))throw Error('Incomplete or invalid questionnaire');
  return req
}
const agreementStates=new Map();
let chosenAgreement=agreements.forms[0].id;
const copyRequest=req=>JSON.parse(JSON.stringify(req));
function agreementState(f){
  if(!agreementStates.has(f.id))agreementStates.set(f.id,copyRequest(f.example));
  return agreementStates.get(f.id)
}
function agreementImport(parent){
  const box=disclosure(parent,'Reopen an agreement request');
  el(box,'p','Choose a complete agreement draft JSON from this browser or the Python agreement command. Review differences before loading.');
  const file=el(el(box,'label','Saved agreement request'),'input');file.type='file';file.accept='.json';
  const results=el(box,'div');results.setAttribute('role','status');
  let generation=0;
  file.onchange=async()=>{
    const ticket=++generation;results.replaceChildren();const current=file.files[0];if(!current)return;
    try{
      if(current.size>65536)throw Error('Request exceeds 64 KiB');
      const req=readAgreementRequest(new TextDecoder('utf-8',{fatal:true}).decode(await current.arrayBuffer()));
      if(ticket!==generation||!box.isConnected)return;
      const form=agreements.forms.find(f=>f.id===req.form_id);
      const last=agreementStates.get(form.id)||form.example, baseline=JSON.stringify(last);
      el(results,'h3',form.title);
      el(results,'small',agreementStates.has(form.id)?'Compared with answers in this tab':'Compared with the fictional example');
      let count=0;
      function difference(title,a,b){
        if(a===b)return;
        count++;const row=el(results,'p',title+' · ');el(row,'del',String(a??''));row.append(' → ');el(row,'ins',String(b))
      }
      difference('Represented party',last.role,req.role);
      for(const field of form.fields)difference(field.label,last.answers[field.id],req.answers[field.id]);
      for(const opt of form.options)difference(opt.label,last.variants[opt.id],req.variants[opt.id]);
      el(results,'p',count+(count===1?' difference':' differences'));
      button(results,'Load agreement answers',()=>{
        if(baseline!==JSON.stringify(agreementStates.get(form.id)||form.example)){
          results.textContent='Your answers changed. Select the file again to compare.';file.value='';return
        }
        agreementStates.set(form.id,copyRequest(req));chosenAgreement=form.id;openTab('agreement')
      })
    }catch{
      if(ticket===generation&&box.isConnected)results.textContent='Cannot read this agreement request. Use a complete, valid draft JSON for a registered agreement (maximum 64 KiB).'
    }
  }
}
function fillAgreementPaper(parent,result){
  parent.replaceChildren();
  if(!result.text)return;
  el(parent,'h2',result.title);
  for(const section of result.sections){
    parent.append('\n\n');const block=el(parent,'section','',section.kind);
    el(block,'h3',section.heading);block.append('\n');el(block,'p',section.body)
  }
}
function downloadableAgreementHtml(result){
  // Use DOM text nodes, not string interpolation into HTML or Word XML.
  const doc=document.implementation.createHTMLDocument(result.title+' · Working draft');
  doc.documentElement.lang='en-GB';
  const meta=doc.createElement('meta');meta.charset='utf-8';doc.head.prepend(meta);
  const csp=doc.createElement('meta');csp.httpEquiv='Content-Security-Policy';
  csp.content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'";
  doc.head.append(csp);
  const style=doc.createElement('style');
  style.textContent='@page{size:A4;margin:23mm}body{font:12pt/1.5 Georgia,serif;max-width:800px;margin:2rem auto;padding:0 1rem;color:#202c35}h2{font-size:20pt}h3{font-size:13pt;break-after:avoid}p{white-space:pre-wrap;overflow-wrap:anywhere}.signature{break-inside:avoid}@media print{body{margin:0;padding:0}.schedule{break-before:page}}';
  doc.head.append(style);
  const main=doc.createElement('main');doc.body.append(main);fillAgreementPaper(main,result);
  return '<!doctype html>\n'+doc.documentElement.outerHTML
}
function agreement(){
  const [side,out]=split('Agreement packs');
  agreementImport(side);
  const menu=select(side,'Choose an agreement',agreements.forms.map(f=>[f.id,f.id+' · '+f.title]));
  menu.value=chosenAgreement;menu.onchange=()=>{chosenAgreement=menu.value;openTab('agreement')};
  const f=agreements.forms.find(f=>f.id===chosenAgreement), state=agreementState(f);
  const role=select(side,'Represented party',f.roles.map(r=>[r,r]));role.value=state.role;role.id='agreement-role';
  el(side,'p','Fictional starting values. Review every answer and commercial election. The represented party changes guidance, not the draft.');
  const inputs={},options={};
  for(const field of f.fields){
    const input=el(el(side,'label',field.label),'input');
    input.type='text';input.required=true;input.dataset.field=field.id;
    if(field.type==='integer'){input.inputMode='numeric';input.placeholder='Whole number'}
    else if(field.type==='date'){input.placeholder='YYYY-MM-DD'}
    input.value=state.answers[field.id]??'';inputs[field.id]=input
  }
  const choices=disclosure(side,'Commercial choices · '+f.options.length);choices.open=true;
  for(const opt of f.options){
    const menu=select(choices,opt.label,[['','Choose a position'],...opt.choices.map(id=>[id,id.replaceAll('_',' ')])]);
    menu.value=state.variants[opt.id]??'';menu.dataset.option=opt.id;options[opt.id]=menu;
    const wording=el(choices,'p','','choice-wording');menu.wording=wording
  }
  button(side,'Reset fictional example',()=>{agreementStates.delete(f.id);openTab('agreement')});
  button(side,'Start empty questionnaire',()=>{
    agreementStates.set(f.id,{action:'draft',form_id:f.id,role:state.role,answers:{},variants:{}});openTab('agreement')
  });
  el(out,'div','For professional review','tag');
  const status=el(out,'p','','note');status.setAttribute('role','status');status.id='agreement-status';
  const paper=el(out,'div','','agreement-paper');paper.id='agreement-paper';paper.tabIndex=0;
  const toolbar=el(out,'div','','no-print');
  let report;
  const textDownload=button(toolbar,'Download agreement text',()=>save(f.id+'-agreement.txt',report.text));
  const htmlDownload=button(toolbar,'Download printable HTML',()=>save(f.id+'-agreement.html',downloadableAgreementHtml(report),'text/html;charset=utf-8'));
  const request=button(toolbar,'Save agreement request',()=>save(f.id+'-agreement.json',JSON.stringify(state,null,2),'application/json'));
  const print=button(toolbar,'Print / PDF',()=>window.print());
  const guidance=el(out,'div','','no-print');guidance.id='agreement-review';
  const reviewDownload=button(toolbar,'Download internal review notes',()=>save(f.id+'-review.txt',
    'INTERNAL — DRAFT FOR SOLICITOR REVIEW\nBrowser checks only. No legal approval or native Word verification.\n\n'+report.negotiation.map(n=>n.issue+'\nYour position: '+n.position+'\nCounterparty position: '+n.counterparty+'\nFallback exchange: '+n.fallback+'\nEscalate when: '+n.escalation).join('\n\n')+'\n\nDecisions and checks\n'+report.decisions.join('\n')));
  el(out,'p','Browser checks only. Revalidate in the Python agreement command. Native Word verification, tracked DOCX and legal approval are not performed here.','no-print');
  function render(){
    state.role=role.value;
    for(const field of f.fields){
      const input=inputs[field.id],v=input.value;
      state.answers[field.id]=field.type==='integer'&&/^[0-9]+$/.test(v)&&Number.isSafeInteger(Number(v))?Number(v):v;
      input.setAttribute('aria-invalid',String(!agreementFieldValid(field,state.answers[field.id])))
    }
    for(const opt of f.options){
      const menu=options[opt.id];state.variants[opt.id]=menu.value;
      const template=f.choice_text[opt.id][menu.value];
      menu.wording.textContent=template?template.replace(/\{([a-z_]+)\}/g,(_,key)=>{
        const field=f.fields.find(field=>field.id===key);
        return field&&agreementFieldValid(field,state.answers[key])?String(state.answers[key]):'['+key+']'
      }):'Select an election to see the proposed wording.';
      menu.setAttribute('aria-invalid',String(!opt.choices.includes(menu.value)))
    }
    try{report=compileAgreement(state)}
    catch{report={status:'blocked',blockers:['Cannot compile this questionnaire. Reopen a trusted copy.'],text:'',sections:[]}}
    const blocked=report.status!=='draft';
    status.textContent=blocked?'BLOCKED_OR_PROVISIONAL · '+report.blockers.join(' / '):
      'DRAFT_FOR_SOLICITOR_REVIEW · Browser questionnaire checks passed. Not authorised for execution.';
    const scroll=paper.scrollTop;fillAgreementPaper(paper,report);paper.scrollTop=scroll;
    for(const b of [textDownload,htmlDownload,request,print,reviewDownload])b.disabled=blocked;
    guidance.replaceChildren();if(blocked)return;
    el(guidance,'h2','Internal negotiation guidance · '+report.role);
    el(guidance,'p','Keep these notes separate from the agreement. They are draft negotiation guidance, not legal advice or authority to concede.');
    for(const note of report.negotiation){
      const block=el(guidance,'section','','guidance');el(block,'h3',note.issue);
      for(const [label,value] of [['Your position',note.position],['Counterparty position',note.counterparty],['Fallback exchange',note.fallback],['Escalate when',note.escalation]]){
        const p=el(block,'p');el(p,'strong',label+': ');p.append(value)
      }
    }
    el(guidance,'h3','Decisions and professional checks');
    const list=el(guidance,'ul');for(const decision of report.decisions)el(list,'li',decision)
  }
  side.addEventListener('input',event=>{if(event.target!==menu&&event.target.type!=='file')render()});
  render()
}
