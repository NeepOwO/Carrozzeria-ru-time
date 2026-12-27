import hashlib,sys,base64,json
from pathlib import Path
src=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(src).hexdigest()=='2b78c582c27e4d6389dff1bc2fc8eccce5d6f47f142ca1de27a18a2a01c07541'
code,data=src.decode().split('\n# BEGIN R8 DATA')
Path('profiles.bin').write_bytes(base64.b64decode(''.join(i[1:] for i in data.splitlines())))
code=code.split('def gui():')[0]
code=code[:code.index('    with open(__file__')]+'''    data=Path(__file__).with_name("profiles.bin").read_bytes()
'''+code[code.index('    if digest(data)'):]
Path('engine.py').write_text(code,encoding='utf8')
