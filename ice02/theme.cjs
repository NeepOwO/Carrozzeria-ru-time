const fs=require('fs'),{createCanvas,Path2D}=require('@napi-rs/canvas'),{GifReader}=require('omggif'),crypto=require('crypto')
const orig='../original/NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc',a=fs.readFileSync(orig),buf=Buffer.from(a),read=i=>a.readUInt32LE(i)
const table=read(20),count=read(24)/16,base=read(36),paths=fs.readFileSync('../analysis/images.tsv','utf8').trim().split(/\r?\n/).map(x=>x.split('\t')[1].split('graphics\\')[1].replaceAll('\\','/'))
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
const pathsSVG=JSON.parse('['+fs.readFileSync('../analysis/ice.html','utf8').split('const icons=[')[1].split(']')[0].replaceAll("'",'"')+']')
const root='NAVIVUP/AVICRZ09/APL/Resource/Mame'
fs.mkdirSync(root,{recursive:true})
const rec=[],icons={}
function ice(r,g,b){
 let hi=Math.max(r,g,b),lo=Math.min(r,g,b),ch=hi-lo,v=Math.round(.27*r+.59*g+.14*b)
 if(hi<7||lo>248||(r>145&&g<50&&b>135)||ch>44&&!(b>=r&&b>=g&&g>=r-10))return [r,g,b]
 const t=v/255
 if(ch>44&&b>g&&g>=r-10)return [Math.round(r*.88),Math.min(255,Math.round(g*1.08+6)),Math.min(255,Math.round(b*1.09+9))]
 if(v<125)return [Math.round(5+t*114),Math.round(16+t*167),Math.round(32+t*220)]
 return [Math.round(61+(v-125)*1.48),Math.round(98+(v-125)*1.18),Math.round(139+(v-125)*.88)]
}
const lookup=new Map()
function recolor(d,i,rev){
 const r=d[i+(rev?2:0)],g=d[i+1],b=d[i+(rev?0:2)],key=(r<<16)+(g<<8)+b
 let m=lookup.get(key);if(!m){m=ice(r,g,b);if(lookup.size<300000)lookup.set(key,m)}
 d[i+(rev?2:0)]=m[0];d[i+1]=m[1];d[i+(rev?0:2)]=m[2]
}
function gif(d){
 let g=new GifReader(d)
 if(g.numFrames()!==1||!(d[10]&128))return
 const info=g.frameInfo(0)
 if(info.has_local_palette)return
 for(let j=0;j<2**((d[10]&7)+1);j++)if(j!==info.transparent_index)recolor(d,13+3*j,false)
}
function custom(name,w,h){
 let cv=createCanvas(w,h),c=cv.getContext('2d')
 if(name==='P32_AV_0038'){
  c.fillStyle='#cef2ff';c.font='bold 19px "Segoe UI"';c.fillText('Bluetooth',4,21,98);c.font='bold 15px "Segoe UI"';c.fillStyle='#89ccff';c.fillText('A U D I O',5,40)
 }else if(name==='P16_AV_0250'||name==='P16_AV_0001'||name==='P16_AV_0260__8x1'){
  let bg=c.createLinearGradient(0,0,0,h);bg.addColorStop(0,'#1e3958');bg.addColorStop(1,'#0b1c34');c.fillStyle=bg;c.fillRect(0,0,w,h)
  if(name==='P16_AV_0001'){
    c.fillStyle='#0b1e33';c.fillRect(0,55,w,h-55)
    c.strokeStyle='#4aaaf026';c.lineWidth=.85
    for(let i=0;i<24;i++){c.beginPath();c.moveTo(300,50+i*3);c.bezierCurveTo(530,-45+i*6,630,74-i*3,840,4-i*5);c.stroke()}
  }else if(w===72){for(let j of [69,139,209]){c.fillStyle='#38556b';c.fillRect(0,j,w,1)}}
  else {c.fillStyle='#355777';c.fillRect(0,0,1,h)}
 }else if(name==='P24_MN_0001'){
  let bg=c.createLinearGradient(0,0,w,h);bg.addColorStop(0,'#06162a');bg.addColorStop(.65,'#103661');bg.addColorStop(1,'#0a1a33');c.fillStyle=bg;c.fillRect(0,0,w,h)
  c.strokeStyle='#4aaaf030';c.lineWidth=.85
  for(let j=0;j<48;j++){let y=228+j*5;c.beginPath();c.moveTo(-50,y);c.bezierCurveTo(185,y+120,255,y-210+j*4,476,y-90);c.bezierCurveTo(697,y+30-j*4,700,y+55-j*7,870,y-220+j*5);c.stroke()}
 }else{
  let id=name==='P32_AV_0011'?-1:Number(name.slice(-4))-521
  let sz=Math.min(53,h-8);c.translate((w-sz)/2,(h-sz)/2);c.scale(sz/24,sz/24)
  let p=new Path2D(id<0?'M6 6l12 12-6 4V2l6 4L6 18':pathsSVG[id])
  c.lineWidth=1.65;c.lineJoin=c.lineCap='round';c.strokeStyle='#9adeff';c.fillStyle='#9adeff1e';if(id>=0)c.fill(p);c.stroke(p)
 }
 return c.getImageData(0,0,w,h).data
}
const lut=Array.from({length:32768},(_,v)=>{let [r,g,b]=ice((v>>10)*8,((v>>5)&31)*8,(v&31)*8);return (r>>3)*1024+(g>>3)*32+(b>>3)})
function bitmap(d,name){
 const off=d.readUInt32LE(10),w=d.readInt32LE(18),h=d.readInt32LE(22),bits=d.readUInt16LE(28),stride=Math.ceil(w*bits/32)*4
 if(d.readUInt32LE(30)!==0||off+stride*h>d.length||d.length-off-stride*h>3||![16,24,32].includes(bits))return
 const img=/^(P24_MN_0001|P32_MN_052[1-9]|P32_AV_0011|P32_AV_0038|P16_AV_0001|P16_AV_0250|P16_AV_0260__8x1)$/.test(name)?custom(name,w,h):null
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const p=off+(h-y-1)*stride+x*bits/8
  if(img){const k=(y*w+x)*4;if(bits===16){d.writeUInt16LE((d.readUInt16LE(p)&32768)|((img[k]>>3)<<10)|((img[k+1]>>3)<<5)|(img[k+2]>>3),p);continue}d[p]=img[k+2];d[p+1]=img[k+1];d[p+2]=img[k];if(bits===32)d[p+3]=img[k+3]}
  else if(bits===16){const v=d.readUInt16LE(p);d.writeUInt16LE((v&32768)|lut[v&32767],p)}
  else if(bits!==32||d[p+3])recolor(d,p,true)
 }
 return img?'drawn':'palette'
}
for(let i=0;i<count;i++){
 const j=table+i*16,path=paths[i],name=path.split('/').pop().split('.')[0],pos=base+read(j+8),len=read(j+12),d=buf.subarray(pos,pos+len),src=a.subarray(pos,pos+len)
 const begin=read(28)+read(j+4);let e=begin;while(a.readUInt16LE(e))e+=2
 if(a.toString('utf16le',begin,e).replaceAll('\\','/')!==path)throw Error(path)
 let mode='palette'
 if(/^(mn|av|om)\//.test(path)&&!path.includes('WP008')){
  if(path.endsWith('.gif')){
   gif(d)
   if(/^P08_AV_002[567]$/.test(name)){
    for(let k=16;k<13+3*(2**((d[10]&7)+1));k+=3){
     if(d[k]>105&&d[k+1]>95&&d[k+2]<d[k]*.88){
      let t=d[k];d[k]=Math.round(t*.52);d[k+1]=Math.round(t*.87);d[k+2]=t
     }
    }
   }
  }else mode=bitmap(d,name)
 }
 if(!src.equals(d)){
  if(path.endsWith('.gif')){let g=new GifReader(d);g.decodeAndBlitFrameRGBA(0,Buffer.alloc(g.width*g.height*4))}
  else if(!src.subarray(0,54).equals(d.subarray(0,54)))throw Error(name)
  rec.push({i,path,pos,len,mode,original:hash(src),ice:hash(d)})
 }
 icons[name]={pos,len,path}
}
if(!buf.subarray(0,base).equals(a.subarray(0,base)))throw Error('Index mismatch')
fs.writeFileSync(root+'/image.iarc',buf)
fs.writeFileSync('changes.json',JSON.stringify({original:hash(a),ice:hash(buf),files:rec},null,1))
console.log(count,rec.length,rec.filter(x=>x.mode==='drawn').length,buf.length,hash(buf))
module.exports={a,buf,icons}

