import sys,match as m
from concurrent.futures import ThreadPoolExecutor
ps=[float(a) for a in sys.argv[1:]]
nb=m.HERE+'/nozzle_p139.82'
with ThreadPoolExecutor(len(ps)) as ex: res=list(ex.map(lambda p:m.evaluate(p,nozzle_base=nb),ps))
for r in res: print(r['tag'],'n21=%.3f r25=%.3f mismatch=%.2f%% rel_angle=%.2f p0rel=%.0f'%(r['nozzle_total_21x'],r['rotor_total_25x'],r['mismatch_pct'],r['rotor_inlet_used']['angle_rel_deg'],r['rotor_inlet_used']['p0_rel']))
