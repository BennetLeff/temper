// The four alternatives are compared in parallel, without granting outputs.
#include "timing.h"
enum { SIX=1, SEVEN=2, STABLE=4, EIGHT=8 };
typedef struct {
    observer base;
    unsigned n, flags;
    int rise;
} capture;

static unsigned current(const capture *c,int t) {
    return current_evidence(&c->base,17,t) ? c->flags : 0;
}
static bool advance(capture *c,observation v) {
    c->flags=0;
    if(c->n<8 && c->base.high!=v.high)c->n++;
    if(!observe(&c->base,v))return false;
    if(v.us==2350 && c->n==6)c->flags=SIX;
    if(c->n==7) {
        if(!c->rise) {
            if(!within(v.us,2530,2890))return frame_error(&c->base);
            c->rise=(int)v.us;
            c->flags=SEVEN;
        }
        if(v.us==c->rise+130)c->flags=STABLE;
    }
    if(c->n==8 && c->base.last_edge==v.us) {
        if(!within(v.us,2860,3100))return frame_error(&c->base);
        c->flags=EIGHT;
        c->n++; // no reissue in later cycles
    }
    if((c->n==6 && v.us>2890)||(c->n==7 && v.us>3100))return frame_error(&c->base);
    return true;
}
static unsigned failures;
static void fault(capture c,observation good) {
    for(int i=0;i<6;i++) {
        capture copy=c;
        observation v=good;
        switch(i) {
            case 0: v.epoch++;break;
            case 1: v.known=false;break;
            case 2: v.permit=false;break;
            case 3: v.us+=10;break;
            case 4: v.us-=10;break;
            case 5: break; // silence
        }
        if(i<5)assert(!advance(&copy,v));
        assert(!current(&copy,(int)good.us));
        failures++;
    }
}
static unsigned check(const int *e,int permit,int end,bool inject) {
    capture c={.base=begin_observation(17)};
    unsigned granted=0;
    int edge=0;
    for(int t=-2000;t<=end;t+=10) {
        if(edge<8 && t==e[edge])edge++;
        observation s=sample(t,permit,edge%2);
        if(inject && t>=2120)fault(c,s);
        if(!advance(&c,s))break;
        unsigned now=current(&c,t);
        assert(now==current(&c,t+9) && !current(&c,t+10) && !(granted&now));
        if(now==SIX)assert(t==2350);
        if(now==SEVEN)assert(t==e[6]);
        if(now==STABLE)assert(t==e[6]+130);
        if(now==EIGHT)assert(t==e[7]);
        granted|=now;
    }
    return granted;
}
int main(void) {
    const int offsets[]={0,600,1010,1340,1540,2140,2550,2880};
    int e[8];
    for(int stress=0;stress<=1;stress++) {
        int total=0;
        for(int s=0;s<=100;s++)for(int r=99;r<=101;r++)for(int b=0;b<256;b++) {
            times(e,offsets,8,s,r,b,stress);
            assert(check(e,s<50?s:50,e[7],false)==15);
            total+=s<=50?s+1:101-s;
        }
        assert(total==1997568);
        printf("%d delayed starts through edge 8, %d us common flight delay.\n",total,30*stress);
    }
    times(e,offsets,8,100,101,255,1);
    assert(e[7]==3100 && check(e,50,3100,true)==15 && failures==594);
    e[7]=5000;assert(check(e,50,3120,false)==7);
    e[6]=5000;assert(check(e,50,3120,false)==1);
    e[5]=5000;assert(!check(e,50,3120,false));
    times(e,offsets,8,100,100,0,0);
    for(int i=1;i<=13;i++) {
        e[7]=e[6]+10*i;
        assert(check(e,50,3120,false)==(SIX|SEVEN));
    }
    puts("594 faults denied. Stable seventh rejects 13 early drops. Held HIGH after edge 7 still passes that gate.");
}
