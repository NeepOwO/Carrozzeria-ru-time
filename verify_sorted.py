from optimize import *
db=(out/'initDB.ru.layout.draft.dat').read_bytes()
d=reorder(db,'sort')
def decode(buf):
 m=entries(buf)
 return [(i,n,m[x]) for i,x,n in refs(buf)]
assert decode(d)==decode(db)
assert sorted(entries(d).values())==sorted(entries(db).values())
z=compress(d)
assert unpack(z,16)==d
print(len(z),438297-len(z))
(out/'initDB.sorted.test.dat').write_bytes(d)
(out/'initDB.sorted.test.dat.compressed').write_bytes(z)
assert compress(src)==Path('analysis/initDB.dat.compressed').read_bytes()
print('Original compressed image identical')
