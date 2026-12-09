"""Rules 76–85: conservative field-level evidence classification, no output columns added."""
FIELDS={0:'fy',1:'invoice_branch',2:'location',3:'month',4:'date',5:'sol',6:'branch',7:'sol',8:'gst',9:'invoice',10:'taxable',11:'cgst',12:'sgst',13:'total',15:'branch'}

def classify(row, group):
    r=list(row); s=group.get('selected'); f=s['fields'] if s else {}; flags=[x for x in (r[14] or '').split('; ') if x]; audit=group.get('audit_flags',[]); result={}
    def issue(i,flag):
        u=flag.upper(); name={0:'FY',1:'INVOICE BRANCH',2:'INVOICE GENERATE LOCATION',3:'MONTH',4:'INVOICE DATE',5:'BRANCH CODE',6:'CLIENT NAME',7:'BRANCH CODE',8:'GST NO',9:'INVOICE NO',10:'TAXABLE AMOUNT',11:'CGST',12:'SGST',13:'TOTAL BILL AMOUNT',15:'ORIGINAL EXTRACTED BRANCH NAME'}[i]
        if u=='MISSING_'+name:return True
        if i in (5,6,7):return any(t in u for t in ('SOL','BRANCH_MATCH','GEOGRAPHICAL','EMBEDDED','ALIAS','UNRESOLVED','AMBIGUOUS')) and not any(t in u for t in ('LOCATION','BILLING','MONTH'))
        if i==1:return 'BILLING' in u
        if i==2:return 'LOCATION' in u
        if i==3:return 'MONTH' in u
        if i==4:return 'DATE' in u
        if i==0:return 'FY_' in u
        if i==8:return u.startswith('GST_')
        if i in (10,11,12,13):return any(t in u for t in ('TAX','TOTAL','ROUNDING','FINANCIAL')) and not u.startswith('GST_')
        return False
    for i,k in FIELDS.items():
        related=[x for x in flags if issue(i,x)]
        if not s: level='D' if group.get('status')=='CONFLICT' else 'C'; reason=flags or ['SOURCE_NOT_SELECTED']
        elif any(any(t in x.upper() for t in ('CONFLICT','MISMATCH','AMBIGUOUS')) for x in related):level='D';reason=related
        elif related or r[i] in (None,''):level='C';reason=related or ['MISSING_FIELD']
        else:
            raw=f.get(k,(None,))[0]
            direct= i==9 or (raw is not None and str(raw)==str(r[i]))
            if i==2:direct=any(v==r[i] and ('SOURCE_CELL:' in e or 'ISSUER_HEADER:' in e) for v,e in group.get('location_evidence',[]))
            if i==6:direct=raw==r[i]
            level='A' if direct else 'B';reason=['DIRECT_SOURCE' if direct else 'VERIFIED_RULE_OR_NORMALIZATION']
        result[str(i+1)]={'category':level,'evidence':reason}
    unmatched=[x for x in flags if not any(issue(i,x) for i in FIELDS)]
    severity=max((v['category'] for v in result.values()),default='C')
    if unmatched:severity=max(severity,'D' if any('CONFLICT' in x or 'MISMATCH' in x for x in unmatched) else 'C')
    if s and not flags:
        for i in FIELDS:
            if result[str(i+1)]['category'] in ('C','D'):flags.append('MISSING_FIELD_'+str(i+1))
    group['verification']={'fields':result,'category':severity,'unassigned_review_flags':unmatched}
    r[14]='; '.join(dict.fromkeys(flags));return tuple(r)
