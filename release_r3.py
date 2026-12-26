from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys
def compile_one(h):
 with open(f'build/R3-{h}.log','w') as log:
  subprocess.run([sys.executable,'-X','utf8','build_ice.py',str(h)],stdout=log,stderr=subprocess.STDOUT,check=True)
 print('OK',h,flush=True)
with ThreadPoolExecutor(3) as pool:list(pool.map(compile_one,[7,9,'base',2,3,4,5,6,8,10,11,12]))
