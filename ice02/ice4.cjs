const fs=require('fs'),{createCanvas}=require('@napi-rs/canvas'),{GifReader,GifWriter}=require('omggif')
const src='NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc',a=fs.readFileSync('../original/'+src),out=fs.readFileSync(src),u=i=>a.readUInt32LE(i)
const groups=require('./buttons.json'),states=new Map(),report=[]
for(let [n,ids] of Object.entries(groups))if([1650,1655,2535,20,25,30,85,90,95,100,145,150,235,250,310,355,540,550,570,590,600,1235,1400,1410,1615,1620,2090,2095,2195,2200,2225,2515,2695,2700,2715,2720,2760,2775,2820,3030,3370].includes(+n))ids.forEach((id,j)=>{if(id&&!states.has(id))states.set(id,j)})
const {Path2D}=require('@napi-rs/canvas')
const symbols=[
['M16 16l5 5 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0','M7 10a4 4 0 0 1 4-4'],
['M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16m6-14v16','M5 14l3-3 5 2 5-5'],
['M12 22S4.5 14 4.5 9.5a7.5 7.5 0 1 1 15 0C19.5 14 12 22 12 22Z','M15 9.5a3 3 0 1 1-6 0 3 3 0 1 1 6 0'],
['M3 3h4.5l2 5-3 2q2 5 7.5 7l2-3 5 2v4q0 2-3 2C10 21 3 14 2 6Q2 3 3 3Z','M14 3a8 8 0 0 1 7 7M14 7a4 4 0 0 1 3 3'],
['M5 21V5q0-2 2-2h10q2 0 2 2v16l-7-5z','M9 8h6'],
['M3 11a9 9 0 1 1 2 7M3 5v6h6','M12 7v6l4 2'],
['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3z','M17.5 14v7M14 17.5h7'],
['M2 11l10-9 10 9M5 9v12h14V9','M10 21v-7h4v7'],
['M9 6a3 3 0 1 1 6 0v6a3 3 0 1 1-6 0ZM5 11a7 7 0 0 0 14 0','M12 18v4M9 22h6'],
['M8 3L5 21M18 3l-3 18','M3 8h18M2 16h18'],
['M4 12h.2M12 12h.2M20 12h.2','M4 12h.2M12 12h.2M20 12h.2'],
['M6 6l12 12-6 4V2l6 4L6 18','M5 12h.1']
]
const mapping=new Map()
for(let [prefix,ids] of [['MN',[521,522,523,524,525,526,527,528,529,570,571]],['MN',[811,813,815,817,819,821,823,825]],['MN',[1001,1003,1007,1009,1011,1017,1013,1015]],['AV',[11]]])ids.forEach((v,i)=>mapping.set('P32_'+prefix+'_'+String(v).padStart(4,'0'),prefix==='AV'?11:i))
mapping.set('P32_MN_1005',9);mapping.set('P32_MN_0572',5);mapping.set('P32_AV_0038',12)
function symbol(b,r,key){
 const id=mapping.get(key)
 if(id==null)return false
 let w=r.readInt32LE(18),h=r.readInt32LE(22),o=r.readUInt32LE(10),cv=createCanvas(w,h),c=cv.getContext('2d')
 if(r[28]!==32||r.readUInt32LE(30)!==0||r.length<o+4*w*h)throw Error(key)
 if(id===12){
  c.font='600 19px "Segoe UI"';c.fillStyle='#edfbff';c.fillText('Bluetooth',2,21,100)
  c.font='bold 13px "Segoe UI"';c.fillStyle='#6ed8ff';c.fillText('A U D I O',3,40)
 }else{
  let sz=Math.min(w-6,h-6,57);c.translate((w-sz)/2,(h-sz)/2);c.scale(sz/24,sz/24)
  c.lineWidth=id===10?3.5:1.75;c.lineJoin=c.lineCap='round'
  c.strokeStyle='#e2f6ff';c.stroke(new Path2D(symbols[id][0]))
  c.strokeStyle='#52d5ff';c.stroke(new Path2D(symbols[id][1]))
 }
 let pix=c.getImageData(0,0,w,h).data,levels=new Set()
 for(let p=o+3;p<o+w*h*4;p+=4)levels.add(r[p])
 let lut=Array.from({length:256},(_,x)=>[...levels].reduce((a,v)=>Math.abs(a-x)<Math.abs(v-x)?a:v))
 r.copy(b)
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let j=o+4*((h-1-y)*w+x),k=4*(y*w+x),alpha=lut[pix[k+3]]
  if(!alpha)r.copy(b,j,o,o+4)
  else {b[j]=pix[k+2];b[j+1]=pix[k+1];b[j+2]=pix[k];b[j+3]=alpha}
 }
 return true
}

function tile(x,y,w,h,state,steps,edge){
 if(w<=20)return y===0?1:3+Math.min(steps-1,Math.floor((1-y/h)*steps))
 if(edge)return 1
 let t=y/h
 return 3+Math.round((1-t)*(steps-1))
}
function panel(b,r,id){
 const g=new GifReader(r),w=g.width,h=g.height,m=g.frameInfo(0),state=states.get(id)
 if(g.numFrames()!==1||m.has_local_palette||m.interlaced||m.transparent_index!==0||m.width!==w||m.height!==h||m.palette_size<8)return
 const pixels=Buffer.alloc(w*h*4);g.decodeAndBlitFrameRGBA(0,pixels)
 const idx=Buffer.alloc(w*h),s=m.data_offset
 for(let steps of [42,32,24,16,12,8,5,3,2,1]){
  if(steps+3>m.palette_size)continue
  let pal=Array(m.palette_size).fill(0),low=[0x0d2038,0x163854,0x085d91,0x101f30,0x0f2132][state],high=[0x274665,0x29608b,0x1faed7,0x1e3247,0x1b3249][state]
  if(w<=20&&state===0){low=0x10253d;high=0x1b3550}
  pal[0]=r.readUIntBE(13,3);pal[1]=[0x395878,0x55c7ef,0xa9f3ff,0x263e53,0x263e53][state];pal[2]=[0x335778,0xbef2ff,0x56cee8,0x20394c,0x20394c][state]
  for(let k=0;k<steps;k++)for(let shift of [0,8,16])pal[k+3]|=Math.round(((low>>shift)&255)*(1-k/Math.max(1,steps-1))+((high>>shift)&255)*k/Math.max(1,steps-1))<<shift
  for(let p=0;p<idx.length;p++){
   if(!pixels[4*p+3])continue
   let x=p%w,y=Math.floor(p/w),edge=!x||!y||x===w-1||y===h-1||[1,-1,w,-w,w+1,w-1,-w+1,-w-1].some(j=>!pixels[4*(p+j)+3])
   idx[p]=tile(x,y,w,h,state,steps,edge)
  }
  let tmp=Buffer.alloc(w*h*3+4096),writer=new GifWriter(tmp,w,h,{palette:pal})
  writer.addFrame(0,0,w,h,idx,{transparent:0});let end=writer.end()
  let z=new GifReader(tmp.subarray(0,end)),start=z.frameInfo(0).data_offset
  if(tmp[start]!==r[s])continue
  let blocks=[],k=start+1
  while(tmp[k]){blocks.push(tmp.subarray(k+1,k+1+tmp[k]));k+=tmp[k]+1}
  let stream=Buffer.concat(blocks),num=r.length-s-3-stream.length
  if(num<Math.ceil(stream.length/255)||num>stream.length)continue
  let dest=Buffer.from(r)
  pal.forEach((v,i)=>dest.writeUIntBE(v,13+i*3,3))
  let p=s+1,q=0
  while(num){let n=Math.ceil((stream.length-q)/num--);dest[p++]=n;stream.copy(dest,p,q,q+n);p+=n;q+=n}
  if(p!==dest.length-2||dest[p]!==0||dest[p+1]!==59)throw Error('length')
  dest.copy(b);return 'panel'
 }
}
function draw(b,r,id){
 let w=b.readInt32LE(18),h=b.readInt32LE(22),bits=b[28],o=b.readUInt32LE(10),stride=Math.ceil(w*bits/32)*4
 if(![3797,1403,3708,1299,1392,5160,2250,3148,3200,3791,377,1336,3158,3720,5594].includes(id))return
 const cv=createCanvas(w,h),c=cv.getContext('2d'),bg=c.createLinearGradient(0,0,w,h)
 bg.addColorStop(0,'#061529');bg.addColorStop(.52,'#10345a');bg.addColorStop(1,'#08182b');c.fillStyle=bg;c.fillRect(0,0,w,h)
 let light=c.createRadialGradient(w*.84,h*.26,0,w*.84,h*.26,w*.51)
 light.addColorStop(0,'#167dc58c');light.addColorStop(1,'#0e397500');c.fillStyle=light;c.fillRect(0,0,w,h)
 c.strokeStyle='#7edaff3b';c.lineWidth=.85
 for(let j=0;j<42;j++){let y=h*(.41+j/87);c.beginPath();c.moveTo(-2,y);c.bezierCurveTo(w*.37,y+h*.54,w*.47,y-h*.7+j*h*.009,w+1,y-h*.06-j*h*.008);c.stroke()}
 if(id===1392||id===5160){c.fillStyle='#0617299c';c.fillRect(0,0,w,h);c.fillStyle='#4a7898';c.fillRect(0,0,1,h)}
 let pix=c.getImageData(0,0,w,h).data
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let i=(y*w+x)*4,j=o+(h-1-y)*stride+x*bits/8
  if(bits===16){
   let v=r.readUInt16LE(j)
   if((v&0x7fff)===0x7c1f){b.writeUInt16LE(v,j);continue}
   b.writeUInt16LE((v&32768)|((pix[i]>>3)<<10)|((pix[i+1]>>3)<<5)|(pix[i+2]>>3),j)
  }else if(bits===24){b[j]=pix[i+2];b[j+1]=pix[i+1];b[j+2]=pix[i]}
 }
 return 'wave'
}
for(let id=0;id<u(24)/16;id++){
 let k=u(20)+id*16,p=u(36)+u(k+8),n=u(k+12),r=a.subarray(p,p+n),b=out.subarray(p,p+n),method=''
 if(r[0]===71&&states.has(id)){
  method=panel(b,r,id)
  if(!method){
   let g=new GifReader(r),m=g.frameInfo(0)
   if(!m.has_local_palette&&g.numFrames()===1){
    let st=states.get(id)
    for(let i=0;i<m.palette_size;i++){
     if(i===m.transparent_index)continue
     let j=m.palette_offset+i*3,t=Math.sqrt((r[j]+r[j+1]+r[j+2])/765)
     let col=[[9,27,51,49,86,121],[11,49,83,60,159,221],[5,68,124,80,209,255],[10,23,39,51,68,90],[10,23,39,51,68,90]][st]
     for(let k=0;k<3;k++)b[j+k]=Math.round(col[k]+(col[k+3]-col[k])*t)
    }
    method='statePalette'
   }
  }
 }
 if(r[0]===66){
  method=draw(b,r,id)
  let start=u(28)+u(k+4),end=start
  while(a.readUInt16LE(end))end+=2
  let key=a.toString('utf16le',start,end).split(/[\\/]/).pop().split('.')[0]
  if(symbol(b,r,key))method='icon'

 }
 if(method)report.push({id,method})
}
fs.mkdirSync('../ru/ice4',{recursive:true})
fs.writeFileSync('../ru/ice4/image.iarc',out)
fs.writeFileSync('../ru/ice4/redraw.json',JSON.stringify(report))
console.log(report.length,states.size,report.filter(x=>x.method==='panel').length,[928,2793,4279].map(id=>report.find(x=>x.id===id)))
