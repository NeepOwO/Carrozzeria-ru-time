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
