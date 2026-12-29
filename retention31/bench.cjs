const {chromium}=require('playwright-core')
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const page=await b.newPage()
 for(const path of ['fixture.js','retention31.js'])await page.addScriptTag({path})
 const data=await page.evaluate(async()=>{
  const now=()=>performance.now(),c=fixture31(),t=now(),s=Retention31.open(c)
  let last=now(),gap=0
  const handle=setInterval(()=>{gap=Math.max(gap,now()-last);last=now()},10)
  await s.run({limit:0})
  const screen=now()-t,summary=s.summary(),joint=summary.concat(s.summary('check'))
  const funded=joint.reduce((n,x)=>n+x.funded,0)
  await s.run({limit:12})
  const first=now()-t
  await s.run({phase:'select',limit:2000})
  const selection=now()-t,selected=s.counts()
  await s.run({phase:'check',limit:2000})
  const validation=now()-t,checked=s.counts(),leaders=s.leaders()
  await s.run({ids:s.panel(),phase:'select',limit:2000})
  const panel=now()-t,final=s.counts()
  clearInterval(handle)
  const priorities=c.returners.map(p=>{const {pairs,...rest}=s.matched(p.id);return rest})
  const changed=Retention31.open({...fixture31(),snapshot:'tighter',premium:20,raise:5,seed:'alternate'})
  await changed.run({limit:2000})
  const alt=changed.leaders().map(x=>x.leader)
  const fullStart=now()
  await s.run({ids:summary.map(x=>x.id),limit:30000})
  const all=s.counts(),fullExtra=now()-fullStart
  return {screen,first,selection,validation,panel,gap,funded,selected,checked,final,fullExtra,all,leaders,priorities,alt,exhaustive:s.leaders(466).map(x=>x.leader)}
 })
 console.log(JSON.stringify(data,null,2))
 }finally{await b.close()}
})()
