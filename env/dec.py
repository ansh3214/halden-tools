"""Decode a CaptureViewport tool-result dump to a PNG.  python -I tools/env/dec.py <dump.txt> <out.png>"""
import sys, re, base64, json
t = open(sys.argv[1], encoding='utf8').read()
m = re.search(r'"data"s*:s*"([A-Za-z0-9+/=]{1000,})', t)
b = m.group(1)
open(sys.argv[2], 'wb').write(base64.b64decode(b))
print('wrote', sys.argv[2], len(b))
