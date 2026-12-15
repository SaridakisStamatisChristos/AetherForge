import {spawn} from "node:child_process";
import {chromium} from "/opt/forge/node_modules/playwright/index.mjs";
import {setTimeout as delay} from "node:timers/promises";
const chunks=[];for await(const chunk of process.stdin)chunks.push(chunk);
const actions=JSON.parse(Buffer.concat(chunks).toString("utf8"));
const server=spawn(process.execPath,["/workspace/server.mjs"],{stdio:["ignore","ignore","inherit"]});
let browser;
try{
 let ready=false;
 for(let i=0;i<100;i++){
  if(server.exitCode!==null)throw Error("server exited");
  try{const r=await fetch("http://127.0.0.1:8080/",{signal:AbortSignal.timeout(200),redirect:"manual"});if(r.status<500){ready=true;break}}catch{}
  await delay(80);
 }
 if(!ready)throw Error("server not ready");
 browser=await chromium.launch({headless:true,args:["--no-sandbox","--disable-dev-shm-usage"]});
 const context=await browser.newContext({serviceWorkers:"block"});
 await context.route("**/*",route=>{
  const u=new URL(route.request().url());
  if(u.origin==="http://127.0.0.1:8080"||u.protocol==="data:"||u.protocol==="blob:")return route.continue();
  return route.abort();
 });
 const page=await context.newPage();page.setDefaultTimeout(4000);
 await page.goto("http://127.0.0.1:8080/",{waitUntil:"domcontentloaded"});
 const output=[];
 for(const a of actions){
  const element=page.locator(a.selector);
  if(a.action==="fill")await element.fill(a.value);
  else if(a.action==="click")await element.click();
  else if(a.action==="wait")await element.waitFor({state:"visible"});
  else if(a.action==="text")output.push(await element.innerText());
  else if(a.action==="value")output.push(await element.inputValue());
  else throw Error("invalid action");
 }
 console.log(JSON.stringify(output));
}finally{try{if(browser)await browser.close();}finally{server.kill("SIGKILL");}}
