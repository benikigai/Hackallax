import sys,subprocess; sys.path.insert(0,'/home/labyoga0/src/reaction-turbine-mvp/candidates/n4r50/cases/stage1_match_rev2')
import match as m,re
c=m.CASES+'/rotor_rev2'
s=open(c+'/system/controlDict').read(); s=re.sub(r'\nendTime [^;]*;','\nendTime 500;',s); s=re.sub(r'\nstartFrom [^;]*;','\nstartFrom startTime;',s); open(c+'/system/controlDict','w').write(s)
m.sh('foamRun -solver fluid',c,'log.fluid1')
f=open(c+'/system/fvSchemes').read()
f=re.sub(r'(div\(phi,U\)|energy)(\s+bounded Gauss) upwind;',r'\1\2 linearUpwind limited;',f); open(c+'/system/fvSchemes','w').write(f)
print(m.run(c,3000,1e-5))
