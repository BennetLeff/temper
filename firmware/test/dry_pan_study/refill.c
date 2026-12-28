/* Reviewer 4, second round: STOP and START, and what START keeps. refill <a|b|c|d> <ring|plate>  */
#define main sweep_main
#include "dry_pan_sweep.c"
#undef main
#ifdef OLD
#define LJ -1.0f
#define AG 0
#else
#define LJ (isinf(G->left_j)?-1.0f:G->left_j/1e3f)
#define AG G->again
#endif
static float lj0; static int boil_t, sp_t, said_t, low_s; 
static void cookon(int max)
{
    boil_t=sp_t=said_t=-1; low_s=0; run_s(2); lj0=LJ;
    for(int t=0;t<max&&on();t++){ run_s(1); if(bulk_c()>=99&&boil_t<0)boil_t=t; if(G->spent&&sp_t<0)sp_t=t; if(!strcmp(mock_sm_get_last_display_message(),"LOW HEAT: SEE WATER")&&said_t<0)said_t=t; if(boil_t<0&&G->loaded&&G->most_w<=301&&G->wait_s==0)low_s++; if(boil_t>=0&&t>boil_t+60)break; }
}
static void out(const char*t){ printf("%s %s | %s | ring=%.0f left0=%.0f boil=%d spent=%d said=%d low_s=%d on=%d fault=%d bulk=%.1f y=%.1f kg=%.2f water=%.2f most=%.0f rst=%u\n",GRP,PLATE?"plate":"ring",t,peak_ring(),lj0,boil_t,sp_t,said_t,low_s,on(),(int)sm_get_context()->fault_code,bulk_c(),s_smp.t_c,G->kg,water_kg(),G->most_w,G->restarts); fflush(stdout);}
static void A(void)
{   /* first pot 1.5 kg boiled 10 min (or until the power is lowered); off; a second pot of cold water on the hot glass */
    static const int rest[]={5,60,300,900}; static const float kg2[]={1.5f,2.5f};
    for(int e=0;e<2;e++)for(int r=0;r<4;r++)for(int w=0;w<2;w++)for(int k=0;k<KINDS;k+=3)for(int s=1+(k/3)%3;s<SENSORS;s+=6){
        knobs(); pan(k,1.5f,SN[s][0],SN[s][1],0.92f,1800); begin(100);
        int t=0; for(;t<2500&&on()&&bulk_c()<99;t++)run_s(1); for(int i=0;i<(e?6000:600)&&on()&&!(e&&G->spent);i++)run_s(1);
        const float used=G->steam_j/1e3f, w1=water_kg(); if(!on())continue; rig_stop(); run_s(rest[r]); set_water(kg2[w]); set_bulk(15); set_pan_c(15); const float y=s_smp.t_c; rig_start(100); clear_peaks(); cookon(3600);
        char b[200]; snprintf(b,200,"%s s=%d first=%s used=%.0f w1=%.2f rest=%d kg2=%.1f y=%.0f",K[k].name,s,e?"spent":"10min",used,w1,rest[r],kg2[w],y); out(b); }
}
static void B(void)
{   /* one pot, cold; STOP after T s and START 5 s later */
    static const int at[]={120,240,400,600}; static const float kg[]={1.5f,3.0f};
    for(int a=0;a<4;a++)for(int w=0;w<2;w++)for(int k=0;k<KINDS;k+=3)for(int s=1+(k/3)%3;s<SENSORS;s+=6){
        knobs(); pan(k,kg[w],SN[s][0],SN[s][1],0.92f,1800); begin(100); go(at[a]); const float y=s_smp.t_c,k1=G->kg,b1=bulk_c(); if(!on())continue; rig_stop(); run_s(5); rig_start(100); cookon(3600);
        char b[200]; snprintf(b,200,"%s s=%d kg=%.1f stop_at=%d y=%.0f bulk=%.0f kg_known=%.2f",K[k].name,s,kg[w],at[a],y,b1,k1); out(b); }
}
static void C(void)
{   /* boiled down to w kg, low heat; STOP; how=0 START at once; 1: one second reads 60 K less; 2: 5 s so; 3: pan off for 10 min, glass and sensor cool, the hot pot back; 4: power off and on */
    static const float ww[]={0.05f,0.1f,0.2f};
    for(int h=0;h<5;h++)for(int w=0;w<3;w++)for(int k=0;k<KINDS;k+=2)for(int s=1+(k/2)%3;s<SENSORS;s+=3){
        knobs(); pan(k,1.0f,SN[s][0],SN[s][1],0.92f,1800); begin(100); int t=0; for(;t<16000&&on()&&!(G->spent);t++)run_s(1); if(!on())continue; set_water(fminf(water_kg(),ww[w])); run_s(5);
        rig_stop(); run_s(20); if(h==1||h==2){ s_read_off=-60; run_s(h==1?1:5); s_read_off=0; run_s(5);} if(h==3){ const float c=bulk_c(); set_glass_c(27); set_pan_c(27); set_bulk(27); run_s(20); set_pan_c(c); set_bulk(c);} if(h==4){ rig_power_up(false);} rig_start(100); clear_peaks();
        lj0=0; run_s(2); lj0=LJ; boil_t=sp_t=said_t=-1; int dry=0; for(t=0;t<9000&&on()&&dry<500;t++){run_s(1); if(G->spent&&sp_t<0)sp_t=t; if(!wet())dry++;}
        char b[200]; snprintf(b,200,"%s s=%d how=%d w=%.2f",K[k].name,s,h,ww[w]); out(b); }
}
static void D(void)
{   /* one big pot, STOP at T s and START 5 s later; then 30 min at the boil: does it keep its power? */
    static const int at[]={300,450,700}; static const float kg[]={2.5f,4.0f};
    for(int a=0;a<3;a++)for(int w=0;w<2;w++)for(int k=1;k<KINDS;k+=3)for(int s=1+(k/3)%3;s<SENSORS;s+=6){
        knobs(); pan(k,kg[w],SN[s][0],SN[s][1],0.92f,1800); begin(100); go(at[a]); const float y=s_smp.t_c,k1=G->kg; if(!on())continue; rig_stop(); run_s(5); rig_start(100); run_s(2); lj0=LJ; boil_t=sp_t=said_t=-1; low_s=0; int t=0;
        for(;t<5400&&on();t++){ run_s(1); if(bulk_c()>=99&&boil_t<0)boil_t=t; if(G->spent&&sp_t<0)sp_t=t; if(boil_t>=0&&t>boil_t+1800)break; }
        char b[200]; snprintf(b,200,"%s s=%d kg=%.1f stop_at=%d y=%.0f kg_known=%.2f after=%d",K[k].name,s,kg[w],at[a],y,k1,sp_t<0?-1:sp_t-boil_t); out(b); }
}
int main(int c,char**v){ PLATE=!strcmp(v[2],"plate"); GRP=v[1]; UnityBegin("r"); UnityDefaultTestRun(v[1][0]=='a'?A:v[1][0]=='b'?B:v[1][0]=='d'?D:C,"",0); return 0;}
