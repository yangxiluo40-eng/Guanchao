"""Run python plugin_cli.py <manifest.json> [--pack plugin.zip] [--sample response.json]."""
import argparse
from pathlib import Path
import json
import zipfile
import extensions

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--pack',type=Path)
    ap.add_argument('--sample',type=Path)
    args=ap.parse_args()
    ms=extensions.decode(args.file.read_bytes())
    for m in ms:print(m['id'],m['version'],m['type'],m['permissions'])
    if args.sample:
        assert len(ms)==1 and ms[0]['type']=='parser'
        print(json.dumps(extensions.parse_rows(args.sample.read_bytes(),ms[0]['config']),ensure_ascii=False,indent=2))
    if args.pack:
        assert len(ms)==1
        raw=json.dumps(ms[0],ensure_ascii=False).encode()
        if len(raw)>32768:raise ValueError('Manifest too large')
        with zipfile.ZipFile(args.pack,'x',zipfile.ZIP_DEFLATED) as z:z.writestr('plugin.json',raw)
