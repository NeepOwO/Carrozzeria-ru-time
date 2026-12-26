const fs=require('fs'),{createCanvas}=require('@napi-rs/canvas'),{GifReader,GifWriter}=require('omggif')
const src='NAVIVUP/AVICRZ09/APL/Resource/Mame/image.iarc',a=fs.readFileSync('../original/'+src),out=fs.readFileSync(src),u=i=>a.readUInt32LE(i)
const groups=require('./buttons.json'),states=new Map(),report=[]
for(let [n,ids] of Object.entries(groups))if([1650,1655,2535,20,25,30,85,90,95,100,145,150,235,250,310,355,540,550,570,590,600,1235,1400,1410,1615,1620,2090,2095,2195,2200,2225,2515,2695,2700,2715,2720,2760,2775,2820,3030,3370].includes(+n))ids.forEach((id,j)=>{if(id&&!states.has(id))states.set(id,j)})
function tile(x,y,w,h,state,steps){
 let t=y/h,focus=state===2,press=state===1,dim=state>=3
 let v=(1-t)*.65+(1-x/w)*.35
 if(press)v=1-v
 if(w<=20)return y===0?1:y===1?2:3+Math.floor(y*steps/h)
 if(y===0||x===0||x===w-1||y===h-1)return 1
 if(y===1)return 2
 return 3+Math.round(v*(steps-1))
}
function panel(b,r,id){
 const g=new GifReader(r),w=g.width,h=g.height,m=g.frameInfo(0),state=states.get(id)
 if(g.numFrames()!==1||m.has_local_palette||m.interlaced||m.transparent_index!==0||m.width!==w||m.height!==h||m.palette_size<8)return
 const pixels=Buffer.alloc(w*h*4);g.decodeAndBlitFrameRGBA(0,pixels)
 const idx=Buffer.alloc(w*h),s=m.data_offset
 for(let steps of [12,8,5,3,2,1]){
  if(steps+3>m.palette_size)continue
  let pal=Array(m.palette_size).fill(0),low=[0x0d2038,0x163854,0x085d91,0x101f30,0x0f2132][state],high=[0x274665,0x29608b,0x1faed7,0x1e3247,0x1b3249][state]
  pal[0]=r.readUIntBE(13,3);pal[1]=[0x395878,0x80e0ff,0xa9f3ff,0x263e53,0x263e53][state];pal[2]=[0x335778,0x4caacf,0x56cee8,0x20394c,0x20394c][state]
  for(let k=0;k<steps;k++)for(let shift of [0,8,16])pal[k+3]|=Math.round(((low>>shift)&255)*(1-k/Math.max(1,steps-1))+((high>>shift)&255)*k/Math.max(1,steps-1))<<shift
  for(let p=0;p<idx.length;p++)idx[p]=pixels[4*p+3]?tile(p%w,Math.floor(p/w),w,h,state,steps):0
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
  if(b[28]===32&&!b.equals(r)){
   let mod=false
   for(let j=b.readUInt32LE(10);j+3<n;j+=4){
    let alpha=r[j+3]
    if(b[j+3]!==alpha)mod=true
   }
   if(mod){
    let w=b.readInt32LE(18),h=b.readInt32LE(22)
    for(let j=b.readUInt32LE(10),k=0;j+3<n;j+=4,k++){
     let t=.58*(Math.floor(k/w)/h)+.42*(1-(k%w)/w),v=(r[j]+r[j+1]+r[j+2])/765
     b[j+3]=r[j+3]
     if(!b[j+3]){r.copy(b,j,j,j+3);continue}
     b[j]=Math.round(198+57*v);b[j+1]=Math.round(114+88*v+49*t);b[j+2]=Math.round(33+112*v+78*t)
    }
    method='masked'
   }
  }
 }
 if(method)report.push({id,method})
}
fs.mkdirSync('../ru/ice3',{recursive:true})
fs.writeFileSync('../ru/ice3/image.iarc',out)
fs.writeFileSync('../ru/ice3/redraw.json',JSON.stringify(report))
console.log(report.length,states.size,report.filter(x=>x.method==='panel').length,[928,2793,4279].map(id=>report.find(x=>x.id===id)))
