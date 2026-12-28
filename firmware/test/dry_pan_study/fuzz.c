/* Reviewer 4: random cooks through the real state machine. fuzz <mode> <ring|plate> <from> <to> [v]  mode 0: inside the first-use rules but left alone until dry; 1: ordinary care, outside them; 2: small loads too */
#define main sweep_main
#include "dry_pan_sweep.c"
#undef main
static uint32_t Z;
static float u01(void){ Z ^= Z<<13; Z ^= Z>>17; Z ^= Z<<5; return (float)(Z>>8)/16777216.0f; }
static float ur(float a,float b){ return a+(b-a)*u01(); }
static int ui(int n){ int i=(int)(u01()*n); return i<n?i:n-1; }
#ifdef OLD
#define LEFTJ INFINITY
#else
#define LEFTJ G->left_j
#endif
static float believed(void){ return (fminf(LEFTJ, fmaxf(G->kg, G->loaded?PDG_LOAD_KG:PDG_LEAST_KG)*2.257e6f)-G->steam_j)/2.257e6f; }
int V; char LOG[1500]; static void lg(const char*f,...){ va_list a; va_start(a,f); size_t n=strlen(LOG); vsnprintf(LOG+n,sizeof LOG-n,f,a); va_end(a);}
static void sensor(float g){ Q.gap_mm=g; R.flat_gap_mm=g; R.gap_mm=fminf(g,0.5f);}
static void cook(int mode,uint32_t seed)
{
    const bool hard=mode==3; if(hard)mode=0; /* 3: inside the rules, the worst pans and sensors only, never the 45 min limit */
    Z = seed*2654435761u ^ 0x5bd1e995u; if(!Z)Z=1; for(int i=0;i<8;i++)u01();
    LOG[0]=0; knobs(); DRIFT_A=DRIFT_P=DRIFT_SLOPE=DRIFT_FROM=0;
    int k=ui(KINDS); float gap=ui(3)?ur(0,1):(ui(2)?1:0), hc=ui(2)?ur(300,3000):300;
    if(hard){ static const int H[]={0,2,3,9,16,17,18,14}; k=H[ui(8)]; gap=ur(0.5f,1); if(ui(2))gap=1; hc=ui(2)?300:ur(300,3000);}
    float kg = mode==0 ? 1.5f+(ui(2)?0:ur(0,1.5f)) : mode==1? ur(0.5f,2.5f) : ur(0.1f,0.6f);
    float t0 = mode==0? ur(8,25) : ui(2)?ur(8,25):ur(25,70);
    float eta=ur(0.82f,0.92f), w = ui(3)?1800:ur(900,1800);
    pan(k,kg,gap,hc,eta,w); Q.rng=R.rng=seed|1u; R.missed = 200; 
    set_bulk(t0); set_pan_c(t0); if(mode && ui(3)==0) set_glass_c(ur(25,t0>25?t0:26));
    g_lag=ur(0.5f,1.0f); g_evap=ur(1,2); g_draft=ur(0.7f,1.5f);
    float first = hard||ui(3)? ur(60,90):100;
    float drA=ui(3)?0:ur(0.1f,0.8f), drP=ur(120,900), sig=ui(3)?0:ur(0.05f,0.3f); float x=0; uint32_t r=seed*7u+1;
    float volt= ui(2)?0:ur(0.01f,0.08f), voltP=ur(60,900);
    s_meter= ur(0.9f,1.05f);
    lg("%s kg=%.2f t0=%.0f gap=%.2f hc=%.0f eta=%.2f w=%.0f lag=%.2f ev=%.1f first=%.0f dr=%.1f/%.0f sig=%.2f volt=%.2f/%.0f met=%.2f |",K[k].name,kg,t0,gap,hc,eta,w,g_lag,g_evap,first,drA,drP,sig,volt,voltP,s_meter);
    rig_power_up(true); rig_start(first); clear_peaks();
    float total=kg, over=-9, danger=-9; int next = 200+ui(1500), nev=ui(7), dry=-1, after=0, t=0, b=0; bool full=first>=99.5f; float dt_w=-1; int sp1=-1; float wsp=-1; unsigned rst=0; int said=0;
    int hold_up=-1; int boil=-1; float ej=0; float t100=-1;
    for(;t<16000 && on() && after<400;t++){
        if(!full && t> 900 && u01()<0.004f){ target(100); full=true; lg(" %d:T100",t);}
        if(hold_up>=0 && t>=hold_up){ target(100); level(10); full=true; hold_up=-1; lg(" %d:T100L10",t);}
        if(nev>0 && t>=next){
            nev--; next=t+60+ui(1500);
            int e=ui(mode?10:4);
            switch(e){
            case 0: { int l=3+ui(8); level(l); lg(" %d:L%d",t,l);} break;
            case 1: level(10); lg(" %d:L10",t); break;
            case 2: { float s=ur(900,1800); w=s; lg(" %d:W%.0f",t,s);} break;
            case 3: { gap=fmaxf(0,fminf(1,gap+ur(-0.4f,0.4f))); sensor(gap); lg(" %d:gap%.2f",t,gap);} break;
            case 4: case 5: { float c=ur(40,95); target(c); hold_up=t+300+ui(4000); lg(" %d:T%.0f",t,c);} break;
            case 6: { rig_stop(); int s=ui(2)?ui(20):ui(1800); if(!wet())break; run_s(s); rig_start(100); full=true; total=water_kg(); lg(" %d:STOP%d,START",t,s);} break;
            case 7: { float a=ur(0.05f,0.5f); set_bulk((bulk_c()*water_kg()+15*a)/(water_kg()+a)); set_water(water_kg()+a); total+=a; lg(" %d:+%.2fkg",t,a);} break;
            case 8: { int s=1+ui(30); level(3); lg(" %d:lift%d",t,s); level(10);} break;
            case 9: { level(3); lg(" %d:L3",t);} break;
            }
        }
        set_stage(w*(1+volt*sinf(6.2832f*t/voltP)));
        s_read_off = (bulk_c()>95?(b++, drA*sinf(6.2832f*b/drP)):0) + ar(sig,60,&x,&r);
        run_s(1); ej+=drawn_w(); if(full&&t100<0)t100=t; if(boil<0&&bulk_c()>=99)boil=t;
        if(G->kg>0) over=fmaxf(over,G->kg-total);
        if(!G->spent && G->loaded){ float d=believed()-water_kg(); if(d>danger){danger=d;dt_w=water_kg();} }
        if(G->spent&&sp1<0){sp1=t;wsp=water_kg();}
        if(G->restarts!=rst){ rst=G->restarts; lg(" %d:again",t);} 
        if(!wet()){ if(dry<0)dry=t; after++; }
        if(V && (t%V==0||peak_ring()>200)) printf("%5d y=%.1f bulk=%.1f ring=%.1f w=%.3f p=%.0f most=%.0f L%d S%d wait%d last%d kg=%.2f steam=%.0f back=%.0f boil=%.0f warm=%.0f eased%d flat%d rst%u base=%.1f top=%.1f\n",t,s_smp.t_c,bulk_c(),pan_ring(),water_kg(),drawn_w(),G->most_w,G->loaded,G->spent,G->wait_s,G->last_wait,G->kg,G->steam_j/1e3,G->back_j/1e3,G->boil_j/1e3,
#ifdef OLD
          0.,0,G->flat,
#else
          G->warm_j/1e3,G->eased,G->flat,
#endif
          G->restarts,G->base_y,G->top_y);
    }
    run_s(30);
    printf("F%d %s %u ring=%.1f over=%.2f danger=%.3f@%.2f dry=%d spent_t=%d wsp=%.2f end=%d fault=%d left=%.2f rst=%u boil=%d t100=%.0f meanw=%.0f | %s\n",hard?3:mode,PLATE?"plate":"ring",seed,peak_ring(),over,danger,dt_w,dry,sp1,wsp,t,(int)sm_get_context()->fault_code,water_kg(),G->restarts,boil,t100,ej/(t+1),LOG);
    fflush(stdout);
}
static int M; static uint32_t A,B;
static void all(void){ for(uint32_t s=A;s<B;s+=OF) cook(M,s); }
int main(int c,char**v){ M=atoi(v[1]); PLATE=!strcmp(v[2],"plate"); A=(uint32_t)atoi(v[3]); B=(uint32_t)atoi(v[4]); OF=c>5?atoi(v[5]):1; V=c>6?atoi(v[6]):0; UnityBegin("fuzz"); UnityDefaultTestRun(all,"fuzz",0); return 0; }
