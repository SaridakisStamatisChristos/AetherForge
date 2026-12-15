"""Native CUDA compilation and optional device differential qualification."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from tests.portable_toolchains import corpus
from aetherforge.emit import emit

def source():
    declarations=[];dispatch=[];rows=[]
    for i,(c,n,values) in enumerate(corpus()):
        s=emit(c,n,"cuda").replace("#include <stdint.h>\n","")
        declarations.append(re.sub(r"\btarget\b",f"target_{i}",s))
        dispatch.append(f"case {i}: out[i]=target_{i}(rows[i].a,rows[i].b); break;")
        rows.extend(f"{{{a}ULL,{b}ULL,{y}ULL,{i}}}" for a,b,y in values)
    return """#include <stdint.h>
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
"""+ "\n".join(declarations)+"""
struct Row { uint64_t a,b,expected; unsigned id; };
__global__ void evaluate(const Row* rows,uint64_t* out,unsigned count) {
 unsigned i=blockIdx.x*blockDim.x+threadIdx.x;
 if(i>=count) return;
 switch(rows[i].id) {
"""+ "\n".join(dispatch)+"""
 default: out[i]=~uint64_t(0);
 }
}
void check(cudaError_t result) {
 if(result!=cudaSuccess) { std::fprintf(stderr,"%s\\n",cudaGetErrorString(result)); std::exit(2); }
}
int main() {
 int devices=0; check(cudaGetDeviceCount(&devices));
 if(devices<1) { std::fprintf(stderr,"No CUDA device\\n"); return 2; }
 const Row host[]={
"""+",\n".join(rows)+"""
 };
 constexpr unsigned n=sizeof(host)/sizeof(host[0]);
 Row* rows=nullptr; uint64_t* out=nullptr;
 check(cudaMallocManaged((void**)&rows,n*sizeof(Row)));
 check(cudaMallocManaged((void**)&out,n*sizeof(uint64_t)));
 std::copy(host,host+n,rows);
 evaluate<<<(n+127)/128,128>>>(rows,out,n);
 check(cudaGetLastError()); check(cudaDeviceSynchronize());
 unsigned errors=0;
 for(unsigned i=0;i<n;i++) if(out[i]!=host[i].expected) { std::fprintf(stderr,"Mismatch %u\\n",i); errors++; }
 check(cudaFree(rows)); check(cudaFree(out));
 std::printf("CUDA device: %u/%u matched\\n",n-errors,n);
 return errors?1:0;
}
"""

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--compile-only",action="store_true")
    p.add_argument("--arch",default="sm_75")
    a=p.parse_args(argv)
    if not re.fullmatch(r"sm_[0-9]{2,3}",a.arch):p.error("invalid CUDA architecture")
    nvcc=shutil.which("nvcc")
    if not nvcc:p.error("native CUDA compiler not available")
    import os
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);src=root/"qualify.cu";src.write_text(source(),encoding="utf-8")
        target=root/("qualify.exe" if os.name=="nt" else "qualify")
        subprocess.run([nvcc,"-std=c++17","-O2","-arch="+a.arch,str(src),"-o",str(target)],check=True,timeout=600)
        print("Native CUDA compilation passed")
        if not a.compile_only:subprocess.run([str(target)],check=True,timeout=120)
    return 0
if __name__=="__main__":raise SystemExit(main())
