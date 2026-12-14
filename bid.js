// K-State, 2026–27. Refit with selection.py when the field changes.
function rosterBidEstimate(margin){
  if(!Number.isFinite(margin))return null;
  const logistic=z=>1/(1+Math.exp(-z));
  const automatic=100*logistic(-4.55685381+0.14952647*margin);
  const remaining=100-automatic;
  const score=-2.93667756+0.23888389*margin;
  const atLarge=remaining*logistic(score+0.40526448);
  return {automatic,atLarge,total:automatic+atLarge,
    historical:automatic+remaining*logistic(score),
    allExtra:automatic+remaining*logistic(score+0.58955799)};
}
function bidDisplay(p){
  if(!Number.isFinite(p))return '—';
  return p<1?'<1%':p>99?'>99%':Math.round(p)+'%';
}
