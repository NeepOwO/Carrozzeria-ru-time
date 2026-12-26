const fs=require('fs'),{createCanvas}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const a=fs.readFileSync('../original/NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc'),buf=fs.readFileSync('../ru/ice4/image.iarc'),icons={}
for(let i=0;i<5768;i++){
 let k=a.readUInt32LE(20)+16*i
 icons[i]={pos:a.readUInt32LE(36)+a.readUInt32LE(k+8),len:a.readUInt32LE(k+12)}
}
function asset(key,modern){
 let {pos,len}=icons[key],b=(modern?buf:a).subarray(pos,pos+len)
 let g=b[0]===71?new GifReader(b):null,w=g?g.width:b.readInt32LE(18),h=g?g.height:b.readInt32LE(22)
 let cv=createCanvas(w,h),c=cv.getContext('2d'),im=c.createImageData(w,h),d=im.data
 if(g)g.decodeAndBlitFrameRGBA(0,d)
 else{
 let bits=b.readUInt16LE(28),stride=Math.ceil(w*bits/32)*4
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
 let i=(y*w+x)*4,j=b.readUInt32LE(10)+(h-y-1)*stride+x*bits/8
 if(bits===16){let v=b.readUInt16LE(j);d[i]=(v>>10&31)*8;d[i+1]=(v>>5&31)*8;d[i+2]=(v&31)*8;d[i+3]=255}
 else {d[i]=b[j+2];d[i+1]=b[j+1];d[i+2]=b[j];d[i+3]=bits===32?b[j+3]:255}
 }}
 c.putImageData(im,0,0);return cv
}

let cv=createCanvas(920,550),g=cv.getContext('2d')
let old=fs.readFileSync('../ru/ice3/image.iarc')
let im=(i,t)=>{if(t)return asset(i,true);let v=icons[i],p=v.pos;let b=Buffer.from(buf.subarray(p,p+v.len));old.copy(buf,p,p,p+v.len);let r=asset(i,true);b.copy(buf,p);return r}
g.fillStyle='#061322';g.fillRect(0,0,920,550)
for(let t of [0,1]){
 let x=20+t*454
 g.fillStyle='#d3eaff';g.font='600 21px Segoe UI';g.fillText(t?'R3   /   Новый контур':'R2   /   До исправления',x,34)
 for(let [i,id] of [1421,4756,2367,5681,3270,847,4192,1764].entries()){
  let px=x+i%4*108,py=56+Math.floor(i/4)*89
  g.drawImage(im(2793,t),px,py,104,85)
  g.drawImage(im(id,t),px-4,py+2)
 }
 for(let [i,id] of [12,435,928,4277].entries()){let x0=x+[0,63,192,305][i];g.drawImage(im(id,t),x0,260)}
 g.fillStyle='#afd2e7';g.font='16px Segoe UI';g.fillText('Угол нажатой кнопки Bluetooth   × 12',x,370)
 let a=im(4277,t),pix=a.getContext('2d').getImageData(0,0,24,12).data
 for(let i=0;i<288;i++){if(!pix[4*i+3])continue;g.fillStyle='rgb('+[...pix.slice(4*i,4*i+3)]+')';g.fillRect(x+12*(i%24),383+Math.floor(i/24)*12,12,12)}
}
fs.writeFileSync('../ru/ice4/compare.png',cv.toBuffer('image/png'))
