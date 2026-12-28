/* Reviewer 4: directed cooks. direct <test> <ring|plate> */
#define main sweep_main
#include "dry_pan_sweep.c"
#undef main
static float WOFF; static int V;
/* the wall sensor's reading does not go to zero with the pan: supplies and noise (rig's own read_stage_power replaced by the linker flag below) */
static void row(const char*n,const char*x){ printf("%s %s %s %s ring=%.1f t=%u state=%d fault=%d dead=%d loaded=%d spent=%d kg=%.2f water=%.2f rst=%u wait=%d y=%.1f\n",n,PLATE?"plate":"ring",K[0].name,x,peak_ring(),s_ms/1000,(int)state_machine_get_state(),(int)sm_get_context()->fault_code,G->dead,G->loaded,G->spent,G->kg,water_kg(),G->restarts,G->wait_s,s_smp.t_c); fflush(stdout);}
/* 1: sensor off the glass, empty pan, one second of the reading off by d at 60 s */
static void t_blip(void)
{
    static const float d[]={0,-0.9f,-1.5f,-2.5f,1.0f,1.5f,2.5f};
    PLATE=true;
    for(int i=0;i<7;i++) for(int k=0;k<KINDS;k+=4){ knobs(); pan(k,0,1,1000,0.92f,1800); Q.detached=true; begin(100); go(60); s_read_off=d[i]; go(1); s_read_off=0; go(1200); run_s(30); char b[80]; snprintf(b,80,"%s blip=%.1f",K[k].name,d[i]); row("blip",b);}    
}
/* 2: 2 kg, lifted in a wait for 5 s and put back empty; the wall sensor reads WOFF W with no pan */
static void t_wall(void)
{
    static const float o[]={0,30};
    for(int i=0;i<2;i++) for(int k=0;k<KINDS;k+=3) for (int s=1;s<SENSORS;s+=3){ knobs(); pan(k,0.8f,SN[s][0],SN[s][1],0.92f,1800); s_wall=1; WOFF=o[i]; begin(100); int t=0; for(;t<2600&&on()&&!(G->wait_s>30&&G->wait_s<100);t++)run_s(1); if(!on()||!G->wait_s) {WOFF=0; continue;} set_stage(0); go(6); const bool d=G->dead; set_water(0); set_stage(1800); clear_peaks(); go(1200); run_s(30); char b[120]; snprintf(b,120,"%s s=%d wall_off=%.0f at=%d dead_at_lift=%d",K[k].name,s,o[i],t,d); row("wall",b); WOFF=0; }
}
int main(int c,char**v){ PLATE=!strcmp(v[2],"plate"); UnityBegin("d"); if(!strcmp(v[1],"blip"))UnityDefaultTestRun(t_blip,"",0); if(!strcmp(v[1],"wall"))UnityDefaultTestRun(t_wall,"",0); return 0;}
