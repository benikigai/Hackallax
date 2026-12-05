import sys,match as m
from concurrent.futures import ThreadPoolExecutor
t=sys.argv[1]
with ThreadPoolExecutor(2) as ex: print(list(ex.map(lambda c:m.run(m.HERE+'/'+c,3000,1e-5),[f'nozzle_{t}',f'rotor_{t}'])))
print(m.mdot(m.HERE+f'/nozzle_{t}'),m.mdot(m.HERE+f'/rotor_{t}'))
