"""Reusable source skills; no historical transaction inputs or private mappings."""
import re
from decimal import Decimal, InvalidOperation

def normalize(value):
    return re.sub(r'[^A-Z0-9]', '', str(value or '').upper())

HEADER_ALIASES = {
 'fy': ('financial year','fiscal year'), 'invoice_branch': ('billing branch','bill issuing branch'),
 'location': ('invoice issuing location','invoice generation location'), 'month': ('billing month','service month'),
 'date': ('tax invoice date','bill date'), 'sol': ('sol code','branch sol id'),
 'branch': ('actual branch','customer branch','recipient branch','customer branch name'),
 'gst': ('recipient gstin','customer gstin'), 'invoice': ('tax invoice no','tax invoice number'),
 'taxable': ('total taxable value','net taxable amount'), 'cgst': ('central gst','cgst amount'),
 'sgst': ('state gst','sgst amount'), 'total': ('invoice total','gross invoice amount','total payable')}
OUTPUT_FIELDS=('fy','invoice_branch','location','month','date','sol','branch','sol','gst','invoice','taxable','cgst','sgst','total','review','branch_raw')

def extend_headers(headers):
    result=dict(headers)
    for field,aliases in HEADER_ALIASES.items():
        for alias in aliases:
            k=normalize(alias)
            if k in result and result[k]!=field: raise ValueError('Conflicting header alias: '+alias)
            result[k]=field
    return result

def recover_inline(rows, records, headers, invoice_id):
    """Recover explicit label:value cells only inside a uniquely anchored block.
    Never use unrelated annexure references as boundaries or value sources.
    """
    by_cell={r['cell']:r for r in records if r['classification']=='INVOICE_CANDIDATE'}
    active=None
    for row in rows:
        anchors=[by_cell[c[1]] for c in row.values() if c[1] in by_cell]
        if any(normalize(c[0])=='TAXINVOICE' for c in row.values()): active=None
        if anchors: active=anchors[0] if len(anchors)==1 and any(headers.get(normalize(c[0]))=='invoice' for c in row.values()) else None
        if not active: continue
        if any(invoice_id(c[0]) and c[1] not in by_cell for c in row.values()): continue
        for c in row.values():
            label,sep,value=str(c[0]).partition(':')
            f=headers.get(normalize(label)); value=value.strip()
            if not sep or not value or not f or f=='invoice': continue
            if f in ('taxable','cgst','sgst','total'):
                try:
                    if not Decimal(value.replace(',','')).is_finite(): continue
                except InvalidOperation: continue
            old=active['fields'].get(f)
            if old is None:
                active['fields'][f]=(value,*c[1:]); active['flags']=[x for x in active['flags'] if x!='MISSING_'+f]
            elif str(old[0])!=value: active['flags'].append('CONFLICT_'+f)
    return records
