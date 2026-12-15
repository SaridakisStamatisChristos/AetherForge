import {spawn} from "node:child_process";
import http from "node:http";
import net from "node:net";
import {setTimeout as delay} from "node:timers/promises";
const chunks=[];for await(const chunk of process.stdin)chunks.push(chunk);
const requests=JSON.parse(Buffer.concat(chunks).toString("utf8"));
const server=spawn(process.execPath,["/workspace/server.mjs"],{stdio:["ignore","ignore","inherit"]});
async function ready(){
 for(let i=0;i<150;i++){
   if(server.exitCode!==null)throw Error("server exited");
   const connected=await new Promise(resolve=>{const s=net.connect(8080,"127.0.0.1");s.setTimeout(100);s.once("connect",()=>{s.destroy();resolve(true)});s.once("error",()=>{s.destroy();resolve(false)});s.once("timeout",()=>{s.destroy();resolve(false)})});
   if(connected)return;await delay(50);
 }throw Error("server not ready");
}
function request(req){
 return new Promise((resolve,reject)=>{
  const headers={...req.headers};const body=Object.hasOwn(req,"body")?Buffer.from(JSON.stringify(req.body)):null;
  if(body){if(!Object.keys(headers).some(k=>k.toLowerCase()==="content-type"))headers["Content-Type"]="application/json";headers["Content-Length"]=body.length;}
  const r=http.request({hostname:"127.0.0.1",port:8080,path:req.path,method:req.method,headers,timeout:5000},res=>{
   const chunks=[];let size=0;res.on("error",reject);
   res.on("data",b=>{size+=b.length;if(size>32768){r.destroy(Error("body limit"));res.destroy(Error("body limit"));}else chunks.push(b)});
   res.on("end",()=>{try{let value=Buffer.concat(chunks).toString("utf8");if(value&&(res.headers["content-type"]??"").toLowerCase().includes("application/json"))value=JSON.parse(value);resolve({status:res.statusCode,body:value});}catch(e){reject(e)}});
  });r.on("timeout",()=>r.destroy(Error("request timeout")));r.on("error",reject);r.end(body??undefined);
 });
}
try{await ready();const results=[];for(const req of requests)results.push(await request(req));console.log(JSON.stringify(results));}
finally{server.kill("SIGKILL");}
