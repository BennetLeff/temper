#include <stdlib.h>
#define main unused_main
#include "test_dry_pan.c"
#undef main
int main(int c,char**v){ PLATE=v[1][0]=='p'; UnityBegin("x"); static const float T[]={50,60,70,80,90},W[]={1.5f,3};
 for(int a=0;a<5;a++)for(int w=0;w<2;w++)for(int k=0;k<FEW;k++)for(int s=0;s<SENSORS;s+=2){ few(k,W[w],s); rig_power_up(true); rig_start(T[a]); const pan_dry_guard_t*g=pan_control_dry_guard();
  float lo=999,hi=0,ylo=999; double sum=0; int n=0,t=0; for(;t<9000&&heating_state();t++){ run_s(1); if(t>=3600){float y=g->y[10]; lo=fminf(lo,bulk_c()); hi=fmaxf(hi,bulk_c()); ylo=fminf(ylo,y); sum+=y; n++;} }
  printf("H to %.0f kg %.1f k%d s%d | t %d n %d read mean %.1f min %.1f water %.1f to %.1f rst %u fault %d\n",(double)T[a],(double)W[w],k,s,t,n,n?sum/n:0,(double)ylo,(double)lo,(double)hi,g->restarts,(int)sm_get_context()->fault_code); } return 0;}
