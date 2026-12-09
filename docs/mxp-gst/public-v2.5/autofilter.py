"""Worksheet AutoFilter implementation from MXP-GST-V2.5 FINAL."""
from pathlib import Path
import tempfile, os

def restore_autofilter(path, row_count):
 # Preserve duplicate approved headers: use worksheet filter, not an Excel table.
 from zipfile import ZipFile
 import re
 path=Path(path)
 fd,tmp=tempfile.mkstemp(suffix='.xlsx',dir=path.parent); os.close(fd)
 try:
  with ZipFile(path) as src, ZipFile(tmp,'w') as dst:
   for info in src.infolist():
    data=src.read(info.filename)
    if info.filename=='xl/worksheets/sheet1.xml':
     data=re.sub(rb'<(?:\w+:)?autoFilter\b[^>]*(?:/>|>.*?</(?:\w+:)?autoFilter>)',b'',data,flags=re.S)
     match=re.search(rb'</((?:\w+:)?sheetData)>',data)
     if not match:raise ValueError('Missing sheetData')
     prefix=match.group(1)[:-len(b'sheetData')]
     tag=b'<'+prefix+b'autoFilter ref="A1:P'+str(row_count).encode()+b'"/>'
     data=data[:match.end()]+tag+data[match.end():]
    dst.writestr(info,data)
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
