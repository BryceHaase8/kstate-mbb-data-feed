# Run inside the staging Playwright session after K-State auto-fill.
assert ev("""const saved=rosterEntries, budget=els.budgetInput.value, a=JSON.stringify(readout());
try{
 rosterEntries=structuredClone(saved);
 els.budgetInput.value='123456';rosterEntries[0].nil=8000000;
 if(JSON.stringify(readout())!==a)throw Error('price');
 const valid=()=>!!rosterMetrics().simulationProjection;
 const plan=saved.filter(e=>DailyRotation.player(playerById(e.playerId)));
 const missing=saved.find(e=>!DailyRotation.player(playerById(e.playerId)));
 rosterEntries=plan.slice(0,5).map(e=>({...e,minutes:40}));
 if(!valid())throw Error('five');
 rosterEntries[4]={...rosterEntries[0]};
 if(valid())throw Error('duplicate');
 rosterEntries[4]={...missing,minutes:40};
 if(!valid()||rosterMetrics().absent!==40)throw Error('40');
 rosterEntries.push({...plan[6],minutes:-1});
 if(valid())throw Error('negative');
 rosterEntries.pop();
 const other=players.find(p=>p.id!==missing.playerId&&!DailyRotation.player(p)&&!rosterEntries.some(e=>e.playerId===p.id));
 rosterEntries[0].minutes=39;rosterEntries.push({...missing,playerId:other.id,minutes:1});
 if(valid()||rosterMetrics().absent!==41)throw Error('41');
 rosterEntries=players.filter(p=>DailyRotation.player(p)?.transfer).slice(0,10).map(p=>({playerId:p.id,minutes:20}));
 if(!valid()||!Number.isFinite(rosterMetrics().expectedWins))throw Error('transfers');
 return true
}finally{rosterEntries=saved;els.budgetInput.value=budget}""")
print('Passed price, five-player, duplicate, negative, 40/41 and ten-transfer checks')
