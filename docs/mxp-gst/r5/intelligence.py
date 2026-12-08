"""R5 candidate: pure, month-independent matching and QA primitives."""
import re
from difflib import SequenceMatcher
from decimal import Decimal
from collections import defaultdict

def key(value):
    return re.sub(r'[^A-Z0-9]+','',str(value or '').upper())

def invoice(value):
    m=re.fullmatch(r'MXP[ /-]*(\d+)',str(value or '').strip(),re.I)
    return 'MXP'+m.group(1) if m else None

def match(original, master, aliases=None, sol=None):
    # master entries: (official name, SOL string); aliases: normalized name -> approved SOL strings
    k=key(original)
    if not k or k in ('SBI','STATEBANKOFINDIA'): return None,'UNRESOLVED',[]
    ids=set((aliases or {}).get(k,[]))
    exact={(n,s) for n,s in master if key(n)==k or s in ids}
    if sol is not None:
        exact={(n,s) for n,s in exact if s.lstrip('0')==str(sol).lstrip('0')}
    if len(exact)==1: return next(iter(exact)),'VERIFIED',[]
    if len(exact)>1: return None,'CONFLICT',sorted(exact)
    candidates=sorted(((SequenceMatcher(None,k,key(n)).ratio(),n,s) for n,s in master),reverse=True)[:5]
    return None,'UNRESOLVED',candidates

def scan(rows):
    # All populated rows and cells, independent of fixed header positions.
    for ri,row in enumerate(rows,1):
        for ci,value in enumerate(row,1):
            number=invoice(value)
            if number: yield number,ri,ci

def location(explicit=None, filename_location=None, approved_location=None):
    values={str(v).strip().upper() for v in (explicit,filename_location,approved_location) if v and str(v).strip()}
    if len(values)==1:return values.pop(),'VERIFIED'
    return None,'LOCATION_CONFLICT' if values else 'LOCATION_UNVERIFIED'

def financial_qa(taxable,cgst,sgst,total):
    if any(v is None for v in (taxable,cgst,sgst,total)):return 'MISSING_FINANCIAL'
    a,b,c,d=map(lambda v:Decimal(str(v)),(taxable,cgst,sgst,total))
    return 'PASS' if abs(a+b+c-d)<=Decimal('0.01') else 'TOTAL_MISMATCH'

def blank_qa(source,output):
    return [k for k,v in source.items() if v is not None and v!='' and (output.get(k) is None or output.get(k)=='')]

def duplicate_qa(records):
    grouped=defaultdict(list)
    for number,values in records:grouped[number].append(values)
    return {n:'CONFLICT' if any(v!=vs[0] for v in vs[1:]) else 'DUPLICATE' for n,vs in grouped.items() if len(vs)>1}
