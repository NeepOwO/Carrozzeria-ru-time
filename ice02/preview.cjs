const fs=require('fs'),{createCanvas,Path2D}=require('@napi-rs/canvas'),{GifReader}=require('omggif')
const {a,buf,icons}=require('./theme.cjs')
const pathsSVG=JSON.parse('['+fs.readFileSync('../analysis/ice.html','utf8').split('const icons=[')[1].split(']')[0].replaceAll("'",'"')+']')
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
for(const k of ['P32_AV_0011','P32_AV_0038','P16_AV_0250','P16_AV_0001','P16_AV_0260__8x1','P08_MN_2040__8x1','P08_AV_0366A','P08_AV_0373A','P08_AV_0375A','P08_AV_0376A','P08_AV_0025','P08_AV_0026','P08_AV_0027','P24_MN_0001']){
 if(!icons[k]){console.log(k);continue}
 for(const t of ['before','after']){fs.mkdirSync('preview/'+t,{recursive:true});fs.writeFileSync('preview/'+t+'/'+k+'.png',asset(k,t==='after').toBuffer('image/png'))}
}
for(let id=521;id<=530;id++)fs.writeFileSync('preview/after/'+id+'.png',asset('P32_MN_0'+id,true).toBuffer('image/png'))
const all=JSON.parse(fs.readFileSync('changes.json','utf8')).files
const lookupMap={}
for(let r of all){
 const k=r.path.split('/').pop().split('.')[0]
 icons[k]=r
 lookupMap[r.path]=r.i
 for(let [folder,modern] of [['old',false],['new',true]]){
  fs.mkdirSync('preview/'+folder,{recursive:true})
  const cv=asset(k,modern)
  if(cv.width<1||cv.height<1)throw Error(k)
  fs.writeFileSync('preview/'+folder+'/'+r.i+'.png',cv.toBuffer('image/png'))
 }
}
fs.writeFileSync('index.js','const files='+JSON.stringify(lookupMap)+';')

