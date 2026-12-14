// Bipartite time allocation. Slots consume distinct players even when eligibility overlaps.
function overlap(rows,slots){
  if(!slots.length||slots.length>5||rows.some(r=>!Number.isFinite(r.min)||r.min<0||r.min>40)||
    Math.abs(rows.reduce((s,r)=>s+r.min,0)-200)>1e-7)return null;
  function possible(time){
    const rest=2*rows.length+1,flex=rest+1,end=flex+slots.length+1;
    const cap=Array.from({length:end+1},()=>new Float64Array(end+1));
    rows.forEach((r,i)=>{
      const p=i*2+1;
      cap[0][p]=r.min;
      cap[p][rest]=40-time;
      cap[p][p+1]=time;
      cap[p+1][flex]=time;
      slots.forEach((job,j)=>{if(r.skills.includes(job))cap[p+1][flex+1+j]=time;});
    });
    cap[rest][end]=(40-time)*5;
    cap[flex][end]=time*(5-slots.length);
    slots.forEach((_,j)=>cap[flex+1+j][end]=time);
    let flow=0;
    while(flow<200-1e-7){
      const prev=new Int32Array(end+1).fill(-1),queue=[0];
      for(let i=0;i<queue.length&&prev[end]<0;i++){
        const u=queue[i];
        for(let v=1;v<=end;v++)if(prev[v]<0&&cap[u][v]>1e-9){
          prev[v]=u;queue.push(v);
        }
      }
      if(prev[end]<0)return false;
      let amount=200;
      for(let v=end;v;v=prev[v])amount=Math.min(amount,cap[prev[v]][v]);
      for(let v=end;v;v=prev[v]){
        cap[prev[v]][v]-=amount;
        cap[v][prev[v]]+=amount;
      }
      flow+=amount;
    }
    return true;
  }
  let low=0,high=40;
  while(low<high){
    const mid=Math.ceil((low+high)/2);
    if(possible(mid))low=mid;else high=mid-1;
  }
  return low;
}
