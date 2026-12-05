"""Shrink matplotlib SVGs in place (round coords, drop metadata and clips) so they fit Notion text uploads.

Usage: python3 tools/lean_svg.py docs/drawings/*.svg
"""
import re,sys,pathlib
def path_d(m):
    d=m.group(1)
    d=re.sub(r'-?\d+\.\d+',lambda x:str(round(float(x.group()))),d)
    toks=d.split()
    out=[];last=None
    for t in toks:
        if t in 'MLz':
            if t=='L' and last=='L': continue
            last=t
        out.append(t)
    return 'd="'+' '.join(out)+'"'
for f in sys.argv[1:]:
    s=pathlib.Path(f).read_text()
    s=re.sub(r'<metadata>.*?</metadata>','',s,flags=re.S)
    s=re.sub(r'<!DOCTYPE[^>]*>|<\?xml[^>]*\?>','',s,flags=re.S)
    s=re.sub(r'\s*\n\s*',' ',s)
    s=re.sub(r'd="([^"]*)"',path_d,s)
    s=re.sub(r'-?\d+\.\d{2,}',lambda m:('%.1f'%float(m.group())).rstrip('0').rstrip('.'),s)

    s=re.sub(r' clip-path="[^"]*"','',s)
    s=re.sub(r'<clipPath>.*?</clipPath>','',s)
    s=re.sub(r'<g>\s*</g>','',s)
    s=re.sub(r'> <','><',s)
    s=re.sub(r" font-family: '[^;\"]*sans-serif;?","",s)
    s=re.sub(r' transform="rotate\(-0 [^"]*\)"','',s)
    s=re.sub(r' id="(?!h)[^"]*"','',s)
    s=re.sub(r'<defs><clipPath.*?</defs>','',s)
    s=re.sub(r'<clipPath[^>]*>.*?</clipPath>','',s)
    s=s.replace('<style type="text/css">*{stroke-linejoin: round; stroke-linecap: butt}</style>','<style>*{stroke-linejoin:round;stroke-linecap:butt}text{font-family:Inter,Helvetica,Arial,sans-serif}</style>')
    s=s.replace(' xmlns:xlink="http://www.w3.org/1999/xlink"','').replace(' version="1.1"','')
    s=re.sub(r'<g>(<[^g][^>]*/>)</g>',r'\1',s)
    s=re.sub(r'<g>(<text[^>]*>[^<]*</text>)</g>',r'\1',s)
    out=pathlib.Path(f)
    out.write_text(s.strip()); print(len(s), out.name)
