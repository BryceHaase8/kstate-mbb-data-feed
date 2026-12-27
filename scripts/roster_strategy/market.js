// Scenario assumptions only. Always start from the unadjusted V6 value.
function marketPrice(value,source,scenario){
 if(!Number.isSafeInteger(value)||value<=0||!['power','otherDI'].includes(source))return null
 const anchors=[0,100000,500000,1000000,2000000,3000000]
 const rates=source==='power'?[0,12.5,45,60,80,95]:[0,12.5,40,50,70,75]
 const i=anchors.findIndex(x=>x>=value)
 const rate=i<0?rates.at(-1):rates[i-1]+(rates[i]-rates[i-1])*(value-anchors[i-1])/(anchors[i]-anchors[i-1])
 return Math.round(value*(1+rate*scenario/7000))
}
if(typeof module!=='undefined')module.exports=marketPrice
