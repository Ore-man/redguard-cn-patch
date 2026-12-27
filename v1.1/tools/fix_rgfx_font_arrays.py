#!/usr/bin/env python3
"""Apply the isolated v1.1 font-array displacement correction.

Usage:
  python fix_rgfx_font_arrays.py RGFX_v1.1_final.EXE RGFX_v1.1_candidate.EXE RGFX_dbc_v1.1_manifest.json

This script refuses inputs with an unexpected SHA-256. It does not modify its input.
"""
import sys, struct, json, re, hashlib
from pathlib import Path
EXPECTED_SHA = "751255434db66589aa7db463d6eefa032322aafed9fe2699848b49a71da21d02"
N_EXPECTED = 2547
STEPS = {0x24e:1,0x250:1,0x44e:2,0x450:2,0x64e:3,0x650:3,0x84e:4,0x850:4,0xa50:5}
def va_to_off(data, addr, length, objs, page_map_off, page_size, data_pages):
    for o in objs:
        if o["base"] <= addr and addr+length <= o["base"]+o["npages"]*page_size:
            rel=addr-o["base"]; page_index=o["firstpage"]-1+rel//page_size
            pg=int.from_bytes(data[page_map_off+page_index*4:page_map_off+page_index*4+3],"big")
            if not pg: raise ValueError("zero LE page")
            off=data_pages+(pg-1)*page_size+rel%page_size
            if off+length>len(data): raise ValueError("mapped bytes outside file")
            return off
    raise ValueError(f"VA not mapped: {addr:#x}")
def main():
    if len(sys.argv)!=4: raise SystemExit(__doc__)
    src,out,manifest_path=map(Path,sys.argv[1:])
    data=bytearray(src.read_bytes()); sha=hashlib.sha256(data).hexdigest()
    if sha!=EXPECTED_SHA: raise SystemExit(f"Unexpected input SHA256: {sha}")
    m=json.loads(manifest_path.read_text(encoding="utf-8")); n=int(m["N"])
    if n!=N_EXPECTED: raise SystemExit(f"Unexpected N={n}")
    h=struct.unpack_from("<I",data,0x3c)[0]
    if data[h:h+2]!=b"LE": raise SystemExit("Not an LE executable")
    ps=struct.unpack_from("<I",data,h+0x28)[0]; ot=struct.unpack_from("<I",data,h+0x40)[0]
    no=struct.unpack_from("<I",data,h+0x44)[0]; po=h+struct.unpack_from("<I",data,h+0x48)[0]
    dp=struct.unpack_from("<I",data,h+0x80)[0]
    objs=[]
    for i in range(no):
        v,b,fl,fp,np,res=struct.unpack_from("<6I",data,h+ot+i*24)
        objs.append(dict(base=b,firstpage=fp,npages=np))
    count=0
    for e in m["log"]:
        note=e.get("note","")
        if not note.startswith("font array "): continue
        mat=re.fullmatch(r"font array (0x[0-9a-fA-F]+) -> (0x[0-9a-fA-F]+)",note)
        if not mat: raise ValueError("bad manifest note: "+note)
        old,wrong=int(mat.group(1),16),int(mat.group(2),16)
        if old not in STEPS: raise ValueError(f"unknown old displacement {old:#x}")
        correct=old+STEPS[old]*2*(n-256)
        off=va_to_off(data,int(e["addr"]),int(e["length"]),objs,po,ps,dp)
        current=struct.unpack_from("<I",data,off)[0]
        if current!=wrong: raise ValueError(f"mismatch at VA {int(e['addr']):#x}: {current:#x} != {wrong:#x}")
        struct.pack_into("<I",data,off,correct); count+=1
    if count!=64: raise ValueError(f"expected 64 patches; changed {count}")
    out.write_bytes(data)
    print(f"Wrote {out}; {count} displacements corrected; SHA256={hashlib.sha256(data).hexdigest()}")
if __name__=="__main__": main()
