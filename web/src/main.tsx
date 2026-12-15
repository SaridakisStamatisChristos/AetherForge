import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

const sample={goal:"absolute distance between integers",function:"distance",variables:["a","b"],examples:[{inputs:[3,1],output:2},{inputs:[1,4],output:3},{inputs:[0,0],output:0},{inputs:[-3,2],output:5}],holdout:[{inputs:[8,-2],output:10},{inputs:[-8,-2],output:6}]};
type Report={accepted:boolean;reason:string;events:Record<string,unknown>[];source?:string;files?:Record<string,string>};
const names:Record<string,string>={"𝔓":"Intent","𝔖":"Semantic graph","ℜ":"Analogy","𝔠":"Generation","𝔳":"Verification","𝔊":"Scoring","♻":"Refinement"};
function valid(x:unknown):x is Report {
  if(typeof x!=='object'||x===null)return false;
  const r=x as Record<string,unknown>;
  return typeof r.accepted==='boolean'&&typeof r.reason==='string'&&Array.isArray(r.events)&&r.events.every(e=>typeof e==='object'&&e!==null&&!Array.isArray(e));
}
function download(name:string,data:string){
  const url=URL.createObjectURL(new Blob([data],{type:'text/plain;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function App(){
 const [spec,setSpec]=useState(JSON.stringify(sample,null,2));
 const [budget,setBudget]=useState(20000);
 const [report,setReport]=useState<Report|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 async function run(){
   setBusy(true);setError('');setReport(null);
   try {
     const payload={spec:JSON.parse(spec),budget,max_size:7};
     const r=await fetch('/api/forge',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
     const data:unknown=await r.json();
     if(!r.ok||!valid(data)) throw Error(JSON.stringify(data));
     setReport(data);
   }catch(e){setError(String(e));}finally{setBusy(false);}
 }
 async function load(file:File|undefined){
   if(!file)return;
   setError('');
   try{
     if(file.size>5000000)throw Error('Report too large');
     const r:unknown=JSON.parse(await file.text());
     if(!valid(r))throw Error('Invalid evidence report');
     setReport(r);
   }catch(e){setError(String(e));}
 }
 return <main><header><span>𝔓 𝔖 ℜ 𝔠 𝔳 𝔊 ♻</span><h1>AetherForge</h1><p>Evidence-driven glyphic synthesis · Local workbench</p></header>
 <section><h2>Specification</h2><p>Supply training and independent holdout examples. Offline mode searches a bounded integer expression grammar.</p>
 <label htmlFor="spec">JSON specification</label><textarea id="spec" spellCheck={false} value={spec} disabled={busy} onChange={e=>setSpec(e.target.value)}/>
 <div className="controls"><label>Search budget <input type="number" min={1} max={20000} value={budget} onChange={e=>setBudget(Number(e.target.value))}/></label>
 <button disabled={busy||!Number.isInteger(budget)||budget<1||budget>20000} onClick={run}>{busy?'Searching…':'Synthesize'}</button>
 <label>Inspect external evidence <input type="file" accept=".json,application/json" disabled={busy} onChange={e=>void load(e.target.files?.[0])}/></label></div>
 {error&&<p role="alert">{error}</p>}</section>
 {report&&<section><h2>Evidence</h2><p className={report.accepted?'pass':'fail'}>{report.accepted?'Accepted on supplied cases':'Not accepted'} · {report.reason}</p>
 <p>Imported reports are not authenticated. Finite tests are not proof of correctness.</p>
 <button onClick={()=>download('evidence.json',JSON.stringify(report,null,2))}>Export report</button>
 {typeof report.source==='string'&&report.accepted&&<><h3>Generated Python</h3><pre>{report.source}</pre><button onClick={()=>download('solution.py',report.source!)}>Export source</button></>}
 {report.events.map((event,i)=><details key={i}><summary>{String(event.glyph??'')} {names[String(event.glyph)]??'Event'} · {i+1}</summary><pre>{JSON.stringify(event,null,2)}</pre></details>)}</section>}
 </main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
