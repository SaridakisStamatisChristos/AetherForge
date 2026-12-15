import { useState,useEffect } from 'react';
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
const typedSample={width:4,variables:{a:"bv",b:"bv"},result:"bv",reference:{op:"add",sort:"bv",args:[{op:"xor",sort:"bv",args:[{op:"var",sort:"bv",value:"a"},{op:"const",sort:"bv",value:0}]},{op:"var",sort:"bv",value:"b"}]}};
function Optimizer(){
 const [contract,setContract]=useState(JSON.stringify(typedSample,null,2));
 const [language,setLanguage]=useState("python");
 const [result,setResult]=useState<Record<string,unknown>|null>(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 async function run(){
   setBusy(true);setError("");setResult(null);
   try{
     const response=await fetch("/api/optimize",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({contract:JSON.parse(contract),language})});
     const data=await response.json();
     if(!response.ok)throw Error(JSON.stringify(data));
     setResult(data);
   }catch(e){setError(String(e));}finally{setBusy(false);}
 }
 return <section><h2>Proof-gated evolutionary optimizer</h2><p>Optimize typed bitvector contracts. The local workbench uses exhaustive equivalence on domains up to 65,536 inputs.</p>
 <label>Typed contract<textarea value={contract} disabled={busy} onChange={e=>setContract(e.target.value)}/></label>
 <div className="controls"><label>Target language <select value={language} disabled={busy} onChange={e=>setLanguage(e.target.value)}>{["python","c","cpp","rust","typescript","go","cuda","sql","wasm"].map(l=><option key={l}>{l}</option>)}</select></label><button disabled={busy} onClick={run}>{busy?"Optimizing…":"Optimize and verify"}</button></div>
 {error&&<p role="alert">{error}</p>}{result&&<><h3>Optimization evidence</h3><p>IR nodes: {String(result.reference_nodes)} → {String(result.candidate_nodes)}</p><pre>{String(result.source)}</pre><button onClick={()=>download("optimization.json",JSON.stringify(result,null,2))}>Export evidence</button><details><summary>Proof and search trace</summary><pre>{JSON.stringify(result,null,2)}</pre></details></>}</section>;
}
const projectSample={goal:"Read a JSON array of integers, print its sum followed by a newline.",examples:[{stdin:"[1,2,3]\n",stdout:"6\n"},{stdin:"[]\n",stdout:"0\n"}],holdout:[{stdin:"[-8,2]\n",stdout:"-6\n"}]};
function ProjectStudio(){
 const [caps,setCaps]=useState({project:false,repository:false});
 const [spec,setSpec]=useState(JSON.stringify(projectSample,null,2));
 const [mode,setMode]=useState("project");
 const [rounds,setRounds]=useState(2);
 const [candidates,setCandidates]=useState(2);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [report,setReport]=useState<Record<string,unknown>|null>(null);
 useEffect(()=>{fetch("/api/capabilities").then(r=>r.json()).then(d=>setCaps({project:d.project===true,repository:d.repository===true})).catch(()=>{});},[]);
 async function run(){
   setBusy(true);setError("");setReport(null);
   try{
     const r=await fetch("/api/"+mode,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({spec:JSON.parse(spec),rounds,candidates})});
     const data=await r.json();if(!r.ok)throw Error(JSON.stringify(data));setReport(data);
   }catch(e){setError(String(e));}finally{setBusy(false);}
 }
 return <section><h2>Project and repository engineering</h2><p>Uses operator-configured models and isolated Docker execution. Repository mode proposes a scoped patch without editing the original.</p>
 {!caps.project?<p>Disabled: launch the server with an explicit provider, endpoint and model to enable project generation.</p>:<>
 <label>Mode <select value={mode} disabled={busy} onChange={e=>setMode(e.target.value)}><option value="project">New Python CLI project</option>{caps.repository&&<option value="repository">Repair configured repository</option>}</select></label>
 <label>Independent I/O contract<textarea value={spec} disabled={busy} onChange={e=>setSpec(e.target.value)}/></label>
 <div className="controls"><label>Repair rounds <input type="number" min={1} max={3} value={rounds} disabled={busy} onChange={e=>setRounds(Number(e.target.value))}/></label><label>Candidate count <input type="number" min={1} max={3} value={candidates} disabled={busy||mode==="repository"} onChange={e=>setCandidates(Number(e.target.value))}/></label><button disabled={busy||![1,2,3].includes(rounds)||![1,2,3].includes(candidates)} onClick={run}>{busy?"Generating and evaluating…":"Run isolated synthesis"}</button></div></>}
 {error&&<p role="alert">{error}</p>}
 {report&&<><h3>{report.accepted===true?"Accepted on supplied cases":"Not accepted"}</h3><button onClick={()=>download("project-evidence.json",JSON.stringify(report,null,2))}>Export report</button>
 {typeof report.patch==="string"&&report.patch&&<><button onClick={()=>download("proposal.patch",String(report.patch))}>Export patch</button><pre>{report.patch}</pre></>}
 {typeof report.files==="object"&&report.files!==null&&Object.entries(report.files).map(([name,value])=><details key={name}><summary>{name}</summary><pre>{String(value)}</pre></details>)}
 <details><summary>Evidence</summary><pre>{JSON.stringify(report,null,2)}</pre></details></>}
 </section>;
}
type RuntimeProfile={kind:string;instructions:string;required:string[]};
function GeneralStudio(){
 const [caps,setCaps]=useState({studio:false,studio_repository:false});
 const [profiles,setProfiles]=useState<Record<string,RuntimeProfile>>({});
 const [goal,setGoal]=useState("Build a stateful notes REST API backed by SQLite.");
 const [profile,setProfile]=useState("python-db");
 const [spec,setSpec]=useState(JSON.stringify({goal:"A stateful notes REST API",profile:"python-db",requirements:["Create and list notes","Persist state between requests"],training:[{label:"create then list",input:[{method:"POST",path:"/notes",body:{text:"hello"}},{method:"GET",path:"/notes"}],expected:[{status:201,body:{id:1,text:"hello"}},{status:200,body:[{id:1,text:"hello"}]}]}],holdout:[{label:"different note",input:[{method:"POST",path:"/notes",body:{text:"alpha"}},{method:"GET",path:"/notes"}],expected:[{status:201,body:{id:1,text:"alpha"}},{status:200,body:[{id:1,text:"alpha"}]}]}]},null,2));
 const [mode,setMode]=useState("run");
 const [rounds,setRounds]=useState(3);
 const [candidates,setCandidates]=useState(2);
 const [busy,setBusy]=useState("");
 const [error,setError]=useState("");
 const [report,setReport]=useState<Record<string,unknown>|null>(null);
 useEffect(()=>{
  fetch("/api/capabilities").then(r=>r.json()).then(d=>setCaps({studio:d.studio===true,studio_repository:d.studio_repository===true})).catch(()=>{});
  fetch("/api/studio/profiles").then(r=>r.json()).then(setProfiles).catch(()=>{});
 },[]);
 async function request(path:string,payload:unknown){
  const r=await fetch("/api/studio/"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  const d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));return d;
 }
 async function draft(){
  setBusy("Planning");setError("");setReport(null);
  try{const d=await request("plan",{goal,profile:profile||null});setSpec(JSON.stringify(d.contract,null,2));setProfile(d.contract.profile);}
  catch(e){setError(String(e));}finally{setBusy("");}
 }
 async function run(){
  setBusy("Engineering");setError("");setReport(null);
  try{setReport(await request(mode,{spec:JSON.parse(spec),rounds,candidates}));}
  catch(e){setError(String(e));}finally{setBusy("");}
 }
 function exportZip(){
  if(!report||typeof report.bundle_b64!=="string")return;
  const bytes=Uint8Array.from(atob(report.bundle_b64),c=>c.charCodeAt(0));
  const url=URL.createObjectURL(new Blob([bytes],{type:"application/zip"}));
  const a=document.createElement("a");a.href=url;a.download="aetherforge-application.zip";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
 const cleanReport=report?Object.fromEntries(Object.entries(report).filter(([k])=>k!=="bundle_b64")):null;
 return <section><div className="studio-title"><div><h2>Application Engineering Studio</h2><p>Requirements → architecture → implementation → build → acceptance → export.</p></div><strong>{Object.keys(profiles).length} runtime profiles</strong></div>
 {!caps.studio&&<p role="status">Launch with a configured model provider to enable engineering. Offline synthesis tools remain available below.</p>}
 <label>Application goal<textarea className="goal-input" value={goal} disabled={!!busy} onChange={e=>setGoal(e.target.value)}/></label>
 <div className="controls"><label>Planning profile <select value={profile} disabled={!!busy} onChange={e=>setProfile(e.target.value)}><option value="">Automatic selection</option>{Object.keys(profiles).map(p=><option key={p}>{p}</option>)}</select></label><button disabled={!!busy||!caps.studio||!goal.trim()} onClick={draft}>Draft acceptance contract</button></div>
 {profiles[profile]&&<p className="runtime-note">{profiles[profile].instructions}</p>}
 <label>Reviewable application contract<textarea value={spec} disabled={!!busy} spellCheck={false} onChange={e=>setSpec(e.target.value)}/></label>
 <p>Review proposed requirements and test expectations. Held-out cases are never sent to implementation or repair prompts.</p>
 <div className="controls"><label>Mode <select value={mode} disabled={!!busy} onChange={e=>setMode(e.target.value)}><option value="run">Build new application</option>{caps.studio_repository&&<option value="patch">Repair configured repository</option>}</select></label>
 <label>Repair rounds <input type="number" min={1} max={3} value={rounds} disabled={!!busy} onChange={e=>setRounds(Number(e.target.value))}/></label><label>Candidate count <input type="number" min={1} max={4} value={candidates} disabled={!!busy||mode==="patch"} onChange={e=>setCandidates(Number(e.target.value))}/></label>
 <button disabled={!!busy||!caps.studio||![1,2,3].includes(rounds)||![1,2,3,4].includes(candidates)} onClick={run}>{busy?busy+"…":"Engineer application"}</button></div>
 {busy&&<p role="status">Running the selected local workflow. Runtime evaluation may take several minutes.</p>}{error&&<p role="alert">{error}</p>}
 {report&&<div className="studio-result"><h3 className={report.accepted===true?"pass":"fail"}>{report.accepted===true?"Accepted":"Not accepted"} · {String(report.reason??"")}</h3>
 <div className="controls">{typeof report.bundle_b64==="string"&&<button onClick={exportZip}>Download source bundle</button>}<button onClick={()=>download("application-evidence.json",JSON.stringify(cleanReport,null,2))}>Export evidence</button>{typeof report.patch==="string"&&report.patch&&<button onClick={()=>download("proposal.patch",String(report.patch))}>Export patch</button>}</div>
 {report.architecture!==undefined&&<details open><summary>Architecture</summary><pre>{JSON.stringify(report.architecture,null,2)}</pre></details>}
 {typeof report.files==="object"&&report.files!==null&&Object.entries(report.files).map(([name,value])=><details key={name}><summary>{name}</summary><pre>{String(value)}</pre></details>)}
 <details><summary>Complete engineering trace</summary><pre>{JSON.stringify(cleanReport,null,2)}</pre></details></div>}
 </section>;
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
 return <main><header><span>𝔓 𝔖 ℜ 𝔠 𝔳 𝔊 ♻</span><h1>AetherForge</h1><p>Universal software engineering · Local-first synthesis and verification</p></header>
 <GeneralStudio/><details className="subsystems"><summary>Algorithm synthesis and specialized engineering tools</summary><section><h2>Specification</h2><p>Supply training and independent holdout examples. Offline mode searches a bounded integer expression grammar.</p>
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
 <Optimizer/><ProjectStudio/></details></main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
