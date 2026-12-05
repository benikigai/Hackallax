import sys,os,shutil,subprocess,re; sys.path.insert(0,'.'); import geom, build_mesh as bm
stages=[int(c) for c in sys.argv[1]]; name=sys.argv[2]; LC,BW,NL=map(float,sys.argv[3:6]); NL=int(NL)
rows=geom.make_rows(stages); row=[r for r in rows if r['name']==name][0]
rd=f'/tmp/claude-1000/s/351810409490/scratchpad/try_{name}_{LC}_{BW}_{NL}'; os.makedirs(rd,exist_ok=True)
geom.write_geo(row,LC,BW,NL,2,rd+'/row.geo')
r=subprocess.run(f'cd {rd}; gmsh -3 row.geo -o row.msh -format msh2 > log 2>&1',shell=True)
L=open(rd+'/row.msh').read().split('\n'); j=L.index('$Elements'); m=int(L[j+1]); c={}
for l in L[j+2:j+2+m]: t=l.split()[1]; c[t]=c.get(t,0)+1
print(name,LC,BW,NL,c)
