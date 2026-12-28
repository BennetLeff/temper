#define main sweep_main
#include "dry_pan_sweep.c"
#undef main
/* holdt <ring|plate> k s kg target ev up trace_every */
int main(int c,char**v){ PLATE=!strcmp(v[1],"plate"); int k=atoi(v[2]),s=atoi(v[3]); float kg=atof(v[4]),tg=atof(v[5]),up=atof(v[7]); int V=atoi(v[8]); GRP="holdt"; UnityBegin("d");
 knobs(); g_evap=atof(v[6]); pan(k,kg,SN[s][0],SN[s][1],c>9?atof(v[9]):0.92f,1800); begin(tg); int t=0,dry=-1,after=0;
 for(;t<40000&&on()&&after<1200;t++){ run_s(1); if(up>0&&water_kg()<up)target(100); if(!wet()){if(dry<0)dry=t;after++;}
  if(V&&(t%V==0||(dry>=0&&t%20==0&&after<400)))printf("%5d y=%.1f bulk=%.1f mid=%.0f ring=%.0f w=%.3f p=%.0f most=%.0f L%d S%d wait%d kg=%.2f steam=%.0f boil=%.0f rst%u\n",t,s_smp.t_c,bulk_c(),pan_mid(),pan_ring(),water_kg(),drawn_w(),G->most_w,G->loaded,G->spent,G->wait_s,G->kg,G->steam_j/1e3,G->boil_j/1e3,G->restarts);}
 run_s(30); line("%s kg=%.2f to=%.0f ev=%.1f gap=%.2f hc=%.0f dry=%d",K[k].name,kg,tg,g_evap,SN[s][0],SN[s][1],dry); return 0;}
