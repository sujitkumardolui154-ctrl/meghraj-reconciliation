"""Sanitized extraction of the final engine's Rule 86 branch."""
def missing_source_row(row, group):
    if group.get('status') != 'MISSING_SOURCE':
        return None
    r = [None] * 16
    r[9] = row[9]
    group['verification'] = {'category': None, 'fields': {}, 'disposition': 'RULE_86_NO_ACTION'}
    return tuple(r)
