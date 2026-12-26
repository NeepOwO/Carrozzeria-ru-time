const fs=require('fs'),{createCanvas}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const a=fs.readFileSync('../original/NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc'),buf=fs.readFileSync('../ru/ice3/image.iarc'),icons={}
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

let cv=createCanvas(1024,728),g=cv.getContext('2d')
g.fillStyle='#061322';g.fillRect(0,0,1024,728)
function text(s,x,y,size,color='#e7f7ff'){g.fillStyle=color;g.font=size+'px Segoe UI';g.fillText(s,x,y)}
text('AVIC-RZ501    /    Ресурсы интерфейса',28,40,25)
for(let t of [0,1]){
 let x=28+494*t
 text(t?'Лёд 02   ·   R2':'Оригинал',x,89,21,'#89dcff')
 let put=(id,y,w,h,dx=0)=>g.drawImage(asset(id,t),x+dx,y,w,h)
 put(3797,107,472,274)
 text('Фон меню',x,405,16)
 put(3708,425,472,49)
 text('Верхняя панель Bluetooth',x,496,16)
 put(2793,514,157,95);put(928,514,144,74,175);put(4277,514,144,74,325)
 text('Плитка меню',x,630,16);text('Кнопка BT',x+175,630,16);text('Нажатие',x+325,630,16)
 put(4279,651,145,62);put(12,656,52,48,184);put(435,656,104,48,260)
}
fs.writeFileSync('../build/Ice02-RU-R2/graphics.png',cv.toBuffer('image/png'))
