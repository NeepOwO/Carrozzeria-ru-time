const fs=require('fs'),{createCanvas,Path2D}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const list=fs.readFileSync('../analysis/images.tsv','utf8').trim().split(/\r?\n/).map(x=>x.split('\t')[1])
let cv=createCanvas(850,380),ctx=cv.getContext('2d');ctx.fillStyle='#567';ctx.fillRect(0,0,850,380)
let p=0
for(let f of list.filter(x=>/P08_MN_303[1-4]|P08_AV_0(366A|373A|375A|376A)|P08_MN_204[0-4]_/.test(x))){
 let b=fs.readFileSync('../'+f),g=new GifReader(b),w=g.width,h=g.height,im=ctx.createImageData(w,h)
 g.decodeAndBlitFrameRGBA(0,im.data);let x=p%6*135,y=Math.floor(p/6)*120;ctx.putImageData(im,x,y);ctx.fillStyle='white';ctx.fillText(f.split('\\').pop(),x,y+90);p++
}
fs.writeFileSync('refs.png',cv.toBuffer('image/png'))
