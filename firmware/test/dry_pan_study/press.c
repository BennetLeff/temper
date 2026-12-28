/* Reviewer 4: the display says LOW HEAT; the cook looks, sees water, presses STOP and START, each time until it is dry. press <ring|plate> <i> <n> */
#define main sweep_main
#include "dry_pan_sweep.c"
#undef main
static void t_press(void)
{
    static const float kg[]={0.8f,1.5f}, seen[]={0.0f,0.3f}; static const int rest[]={2,120,900};
    for(int m=0;m<2;m++)for(int r=0;r<3;r++)for(int v=0;v<2;v++)for(int k=0;k<KINDS;k+=2)for(int s=(k/2+m)%2;s<SENSORS;s+=2){
        if(!mine())continue;
        knobs(); pan(k,kg[m],SN[s][0],SN[s][1],0.92f,1800); early(70);
        int t=0,dry=-1,after=0,n=0; float last=-1; bool was=false;
        for(;t<20000&&on()&&after<500;t++){ run_s(1); if(G->spent&&!was)last=water_kg(); was=G->spent;
            if(G->spent&&water_kg()>seen[v]&&n<12){ n++; rig_stop(); run_s(rest[r]); rig_start(100); was=false; }
            if(!wet()){if(dry<0)dry=t;after++;} }
        run_s(30);
        line("%s kg=%.1f rest=%d stops_pressing_under=%.1f gap=%.2f hc=%.0f presses=%d lastwater=%.2f dry=%d",K[k].name,kg[m],rest[r],seen[v],SN[s][0],SN[s][1],n,last,dry);
    }
}
int main(int c,char**v){ GRP="press"; PLATE=!strcmp(v[1],"plate"); SHARD=atoi(v[2]); OF=atoi(v[3]); UnityBegin("d"); UnityDefaultTestRun(t_press,"",0); return 0;}
