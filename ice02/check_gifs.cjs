const fs=require('fs'),{GifReader}=require('omggif'),assert=require('assert')
const [a,b]=process.argv.slice(2).map(p=>fs.readFileSync(p)),u=i=>a.readUInt32LE(i)
let count=0
for(let j=u(20);j<u(20)+u(24);j+=16){
 let p=u(36)+u(j+8),n=u(j+12),x=a.subarray(p,p+n),y=b.subarray(p,p+n)
 if(x[0]!=71||x.equals(y))continue
 const g=new GifReader(x),h=new GifReader(y),idx=(j-u(20))/16
 assert(x.subarray(0,13).equals(y.subarray(0,13))&&g.numFrames()==h.numFrames(),idx)
 for(let k=0;k<g.numFrames();k++){
  const m=g.frameInfo(k),t=h.frameInfo(k)
  for(const key of ['x','y','width','height','transparent_index','delay','disposal','interlaced','has_local_palette','palette_size','data_offset'])assert.strictEqual(m[key],t[key],idx+' '+key)
  if(m.transparent_index!=null){let o=m.palette_offset+3*m.transparent_index;assert(x.subarray(o,o+3).equals(y.subarray(o,o+3)),idx)}
  const l=Buffer.alloc(g.width*g.height*4),r=Buffer.alloc(l.length)
  g.decodeAndBlitFrameRGBA(k,l);h.decodeAndBlitFrameRGBA(k,r)
  for(let i=3;i<l.length;i+=4)if(l[i]!==r[i])throw Error('alpha '+idx)
 }
 count++
}
console.log('GIF masks OK',count)
