const fs=require('fs'),{createCanvas,loadImage}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const rows=require('./changes.json').files;let c=createCanvas(920,850),g=c.getContext('2d');g.fillStyle='#192430';g.fillRect(0,0,920,850);g.font='12px Segoe UI'
;(async()=>{let idx=0;for(let i of [377,724,849,1299,1336,1403,1672,1737,1746,2250,2348,3139,3148,3158,3200,3708,3720,3791,3796,3797,3802,4081,4200,4646,4737,4956,5558,5562,5594,4277,5148,1864]){if(!fs.existsSync('preview/old/'+i+'.png'))continue;
let a=await loadImage('preview/old/'+i+'.png'),x=idx%4*230,y=Math.floor(idx/4)*106,s=Math.min(218/a.width,82/a.height,1.3);g.drawImage(a,x,y,a.width*s,a.height*s);g.fillStyle='white';g.fillText(i+' '+a.width+'x'+a.height,x,y+96);idx++}fs.writeFileSync('sample.png',c.toBuffer('image/png'))})()

