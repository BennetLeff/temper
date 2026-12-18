// Nominal 3 V replay only. All shunt observations in microvolts.
'use strict';
const slots=[320,520,900,1300,...Array.from({length:21},(_,i)=>1790+10*i)];
function qualifies(rows) {
    if(!Array.isArray(rows)||rows.length!==slots.length)return false;
    let start=-1, count=0;
    for(const [i,us] of slots.entries()){
        const r=rows[i];
        if(!r || r.us!==us || r.coherent!==true ||
           !Number.isFinite(r.wire)||!Number.isFinite(r.uv))return false;
        if(us===520||us===1300){
            if(r.uv<2000)return false;
            continue;
        }
        if(r.wire<1.8)return false;
        if(r.uv>=190 && r.uv<=1000)continue;
        if(us<=1790 || us>=1990 || r.uv < -100 || r.uv>170)return false;
        if(!count)start=i;
        if(i!==start+count || ++count>3)return false;
    }
    return count>0;
}
module.exports={qualifies,slots};
