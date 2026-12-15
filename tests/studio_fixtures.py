"""Independent, handwritten fixture applications; no LLM output is simulated as live inference."""
import json
from pathlib import Path
from aetherforge.studio_contract import ApplicationSpec
from aetherforge.studio_profiles import PROFILES

def stdio(profile,files):
    d={"goal":"Echo exact ASCII text","profile":profile,"requirements":["Preserve all input bytes"],"training":[{"label":"training","input":"hello world\n","expected":"hello world\n"}],"holdout":[{"label":"holdout","input":"second line\nmore\n","expected":"second line\nmore\n"}]}
    return ApplicationSpec.load(d,PROFILES),files
def http(profile,files,expected):
    d={"goal":"Return the requested value","profile":profile,"requirements":["Respond to GET /value"],"training":[{"label":"first","input":[{"method":"GET","path":"/value?q=first"}],"expected":[{"status":200,"body":expected("first")}]}],"holdout":[{"label":"second","input":[{"method":"GET","path":"/value?q=second"}],"expected":[{"status":200,"body":expected("second")}]}]}
    return ApplicationSpec.load(d,PROFILES),files

def example(filename,source):
    return ApplicationSpec.load(json.loads((Path(__file__).resolve().parents[1]/"examples"/filename).read_text()),PROFILES),source

PY_HTTP="""from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from urllib.parse import urlparse,parse_qs
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        value=parse_qs(urlparse(self.path).query)['q'][0]
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(json.dumps({'value':value}).encode())
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
NODE_HTTP="""import http from 'node:http';
http.createServer((req,res)=>{
 const u=new URL(req.url,'http://127.0.0.1:8080');
 res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({value:u.searchParams.get('q')}));
}).listen(8080,'127.0.0.1');
"""
DB_SERVER="""from http.server import BaseHTTPRequestHandler,HTTPServer
import sqlite3,json
db=sqlite3.connect('/tmp/notes.db')
with open('/workspace/schema.sql') as f:db.executescript(f.read())
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data):
        self.send_response(status);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(data).encode())
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        cur=db.execute('INSERT INTO notes(text) VALUES (?)',(d['text'],));db.commit()
        self.reply(201,{'id':cur.lastrowid,'text':d['text']})
    def do_GET(self):
        self.reply(200,[{'id':i,'text':t} for i,t in db.execute('SELECT id,text FROM notes ORDER BY id')])
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
WORKER=PY_HTTP.replace("8080","8081").replace("{'value':value}","{'value':value.upper()}")
FRONT="""from http.server import BaseHTTPRequestHandler,HTTPServer
import urllib.request
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with urllib.request.urlopen('http://127.0.0.1:8081'+self.path,timeout=3) as r:data=r.read()
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(data)
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
WEB_SERVER="""import http from 'node:http';
import fs from 'node:fs';
http.createServer((req,res)=>{
 const u=new URL(req.url,'http://127.0.0.1:8080');
 if(u.pathname==='/sum'){
  res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({result:Number(u.searchParams.get('a'))+Number(u.searchParams.get('b'))}));
 }else if(u.pathname==='/'){
  res.writeHead(200,{'Content-Type':'text/html'});res.end(fs.readFileSync('/workspace/public/index.html'));
 }else{res.writeHead(404);res.end();}
}).listen(8080,'127.0.0.1');
"""
WEB_PAGE="""<!doctype html><html><body>
<input id="a"><input id="b"><button id="add">Add</button><div id="result"></div>
<script>
document.getElementById('add').onclick=async()=>{
 const q=new URLSearchParams({a:document.getElementById('a').value,b:document.getElementById('b').value});
 const response=await fetch('/sum?'+q);const data=await response.json();
 const result=document.getElementById('result');result.textContent=data.result;result.dataset.ready='true';
};
</script></body></html>
"""
DESKTOP="""import tkinter as tk
def create_app(root):
    entry=tk.Entry(root,name='entry');entry.pack()
    result=tk.Label(root,name='result',text='');result.pack()
    def submit():result.configure(text=str(int(entry.get())*2))
    tk.Button(root,name='submit',text='Double',command=submit).pack()
"""

def fixtures():
    fs={
     "python-cli":stdio("python-cli",{"main.py":"import sys\nsys.stdout.write(sys.stdin.read())\n"}),
     "node-cli":stdio("node-cli",{"main.mjs":"process.stdin.pipe(process.stdout);\n"}),
     "c-native":stdio("c-native",{"main.c":"#include <stdio.h>\nint main(void){int c;while((c=getchar())!=EOF)putchar(c);return 0;}\n","src/module.c":"int forge_unused(void){return 0;}\n"}),
     "cpp-native":stdio("cpp-native",{"main.cpp":"#include <iostream>\nint main(){std::cout << std::cin.rdbuf();}\n","src/module.cpp":"int forge_unused(){return 0;}\n"}),
     "rust-native":stdio("rust-native",{"main.rs":"use std::io::{self,Read,Write};fn main(){let mut b=Vec::new();io::stdin().read_to_end(&mut b).unwrap();io::stdout().write_all(&b).unwrap();}\n"}),
     "go-native":stdio("go-native",{"main.go":"package main\nimport (\"io\";\"os\")\nfunc main(){io.Copy(os.Stdout,os.Stdin)}\n","go.mod":"module example.org/forgefixture\n\ngo 1.23\n"}),
     "python-api":http("python-api",{"server.py":PY_HTTP},lambda q:{"value":q}),
     "python-db":example("application-api.json",{"server.py":DB_SERVER,"schema.sql":"CREATE TABLE notes(id INTEGER PRIMARY KEY,text TEXT NOT NULL);\n"}),
     "python-distributed":http("python-distributed",{"server.py":FRONT,"worker.py":WORKER},lambda q:{"value":q.upper()}),
     "node-api":http("node-api",{"server.mjs":NODE_HTTP},lambda q:{"value":q}),
     "web-fullstack":example("application-web.json",{"server.mjs":WEB_SERVER,"public/index.html":WEB_PAGE}),
     "desktop-tk":example("application-desktop.json",{"app.py":DESKTOP})
    }

    fastapi="""from fastapi import FastAPI
import uvicorn
app=FastAPI()
@app.get('/value')
def get(q:str):return {'value':q}
if __name__=='__main__':uvicorn.run(app,host='127.0.0.1',port=8080,log_level='warning')
"""
    flask="""from flask import Flask,request
app=Flask(__name__)
@app.get('/value')
def get():return {'value':request.args['q']}
if __name__=='__main__':app.run(host='127.0.0.1',port=8080,use_reloader=False)
"""
    express="""import express from 'express';
const app=express();app.get('/value',(req,res)=>res.json({value:req.query.q}));
app.listen(8080,'127.0.0.1');
"""
    react="""import React,{useState} from 'react';
export default function App(){
 const [a,A]=useState(''),[b,B]=useState(''),[result,R]=useState(null);
 async function add(){const q=new URLSearchParams({a,b});const r=await fetch('/sum?'+q);R((await r.json()).result)}
 return <><input id="a" value={a} onChange={e=>A(e.target.value)}/><input id="b" value={b} onChange={e=>B(e.target.value)}/><button id="add" onClick={add}>Add</button><div id="result" data-ready={result!==null?'true':'false'}>{result}</div></>
}
"""
    react_server="""import express from 'express';
import path from 'node:path';
const app=express();
app.get('/sum',(req,res)=>res.json({result:Number(req.query.a)+Number(req.query.b)}));
app.use(express.static(path.resolve('dist')));
app.listen(8080,'127.0.0.1');
"""
    fs["fastapi"]=http("fastapi",{"server.py":fastapi,"requirements.txt":"fastapi==0.115.12\nuvicorn==0.34.2\n"},lambda q:{"value":q})
    fs["flask"]=http("flask",{"server.py":flask,"requirements.txt":"Flask==3.1.0\n"},lambda q:{"value":q})
    fs["express"]=http("express",{"server.mjs":express,"package.json":'{"type":"module","dependencies":{"express":"5.1.0"}}'},lambda q:{"value":q})
    base,_=fs["web-fullstack"]
    d=base.data();d["profile"]="react-fullstack"
    fs["react-fullstack"]=(ApplicationSpec.load(d,PROFILES),{"server.mjs":react_server,"package.json":'{"type":"module","dependencies":{"react":"19.1.0","react-dom":"19.1.0","vite":"6.3.6","express":"5.1.0"}}',"index.html":'<!doctype html><html><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>',"src/App.jsx":react,"src/main.jsx":"import React from 'react';import {createRoot} from 'react-dom/client';import App from './App.jsx';createRoot(document.getElementById('root')).render(<App/>);"})
    fs["rust-cargo"]=stdio("rust-cargo",{"Cargo.toml":'[package]\nname="forge_app"\nversion="0.1.0"\nedition="2021"\n',"Cargo.lock":'version = 4\n\n[[package]]\nname = "forge_app"\nversion = "0.1.0"\n',"src/main.rs":fs["rust-native"][1]["main.rs"]})
    fs["cmake-native"]=stdio("cmake-native",{"CMakeLists.txt":"cmake_minimum_required(VERSION 3.16)\nproject(ForgeFixture LANGUAGES CXX)\nadd_executable(forge_app main.cpp)\n","main.cpp":fs["cpp-native"][1]["main.cpp"]})
    return fs
