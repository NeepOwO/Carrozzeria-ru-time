const fs=require('fs'),{createCanvas,loadImage}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const rows=require('./changes.json').files;let c=createCanvas(920,640),g=c.getContext('2d');g.fillStyle='#192430';g.fillRect(0,0,920,640);g.font='12px Segoe UI'
;(async()=>{let idx=0;for(let i of [928,2793,4279,3708,1392,5160,3797,1421,12,435].concat(rows.filter(x=>/P08_MN_30[1234].\.gif/.test(x.path)).map(x=>x.i)).slice(0,24)){
let a=await loadImage('preview/old/'+i+'.png'),x=idx%4*230,y=Math.floor(idx/4)*106,s=Math.min(218/a.width,82/a.height,1.3);g.drawImage(a,x,y,a.width*s,a.height*s);g.fillStyle='white';g.fillText(i+' '+a.width+'x'+a.height,x,y+96);idx++}fs.writeFileSync('sample.png',c.toBuffer('image/png'))})()
