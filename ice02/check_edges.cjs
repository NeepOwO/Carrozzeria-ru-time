const fs=require('fs'),{GifReader}=require('omggif')
const a=fs.readFileSync(process.argv[2]),u=i=>a.readUInt32LE(i)
let count=0
for(let {id,method} of require('../ru/ice4/redraw.json')){
 if(method!=='panel')continue
 let k=u(20)+id*16,p=u(36)+u(k+8),b=a.subarray(p,p+u(k+12)),g=new GifReader(b),w=g.width,h=g.height,im=Buffer.alloc(w*h*4)
 g.decodeAndBlitFrameRGBA(0,im)
 let outline=b.readUIntBE(16,3),checked=0
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let j=y*w+x
  if(!im[j*4+3])continue
  let edge=w<=20?y===0:!x||!y||x===w-1||y===h-1||[1,-1,w,-w,w+1,w-1,-w+1,-w-1].some(t=>!im[(j+t)*4+3])
  let color=im.readUIntBE(4*j,3)
  if(edge!==(color===outline)||color===b.readUIntBE(19,3))throw Error('Stray line '+id+' '+x+','+y)
  checked+=Number(edge)
 }
 if(!checked&&w>20)throw Error('Empty '+id)
 count++
}
console.log('Outlines verified',count)
