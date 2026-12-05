import re, numpy as np
def _body(path):
    t=open(path).read()
    t=re.sub(r'/\*.*?\*/','',t,flags=re.S); t=re.sub(r'//.*','',t)
    return t
def read_points(case):
    t=_body(case+'/constant/polyMesh/points'); i=t.index('(',t.index('FoamFile{') if 'FoamFile{' in t else 0)
    m=re.search(r'\n\s*(\d+)\s*\n\(',t); n=int(m.group(1)); s=t[m.end():]
    a=np.array(re.findall(r'\(([^()]+)\)',s)[:n]); return np.array([list(map(float,x.split())) for x in a])
def read_faces(case):
    t=_body(case+'/constant/polyMesh/faces'); m=re.search(r'\n\s*(\d+)\s*\n\(',t); n=int(m.group(1)); s=t[m.end():]
    return [list(map(int,x.split())) for x in re.findall(r'\d+\(([^()]+)\)',s)[:n]]
def read_boundary(case):
    t=_body(case+'/constant/polyMesh/boundary'); out={}
    for m in re.finditer(r'(\w+)\s*\{([^}]*)\}',t):
        b=m.group(2)
        if 'nFaces' in b: out[m.group(1)]=(int(re.search(r'nFaces\s+(\d+)',b).group(1)),int(re.search(r'startFace\s+(\d+)',b).group(1)))
    return out

def read_field(path):
    """internalField of an ASCII volScalar/VectorField -> ndarray (or scalar for uniform)"""
    t=open(path).read(); t=re.sub(r'/\*.*?\*/','',t,flags=re.S)
    i=t.index('internalField'); s=t[i:]
    if re.match(r'internalField\s+uniform',s):
        m=re.match(r'internalField\s+uniform\s+(\([^)]*\)|\S+?);',s)
        v=m.group(1); return np.array(list(map(float,v.strip('()').split()))) if v.startswith('(') else float(v)
    m=re.search(r'nonuniform\s+List<\w+>\s*(\d+)\s*\(',s); n=int(m.group(1)); body=s[m.end():]
    if body.lstrip().startswith('('):
        vals=re.findall(r'\(([^()]+)\)',body)[:n]
        return np.array([list(map(float,v.split())) for v in vals])
    end=body.index('\n)'); return np.array(body[:end].split(),dtype=float)[:n]
