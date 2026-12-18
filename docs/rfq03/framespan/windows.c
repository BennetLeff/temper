/* Timing comparison for discrete feedback. The command and capture use
 * the same clock. No firmware installation or physical gate exists here. */
#include "receiver.h"
#include <assert.h>
#include <stdio.h>

static int up10(int us100) { return 10*((us100+999)/1000); }
static void search(void) {
    int length=0, best=2000, winner=0, count=0;
    // Require a HIGH from 1980 to 2009, including independent delays.
    for (int n=560;n<=2000;n+=10) {
        if (99*(n+350)<=200900 || up10(101*n+28000)>1980) continue;
        assert(!length);
        length=n;
    }
    assert(length==1680);
    for (int h=10;h<length-550;h+=10) {
        int l=length-550-h;
        int t=up10(h*101+5000), u=up10(l*101+18000);
        int bound=t>u ? t : u;
        if (bound<best) { best=bound; count=0; }
        if (bound==best) { winner=h; count++; }
    }
    assert(best==690 && count==1 && winner==630);
    printf("Schedule: %d us period, %d us second HIGH, %d us second LOW. Latest sampled width %d us.\n",
        length,winner,length-550-winner,best);
}

static bool frame(int permit, int qualify, int rate, int pattern, const int *offsets) {
    int e[6];
    for (int i=0;i<6;i++) {
        int delay=(pattern>>i)&1 ? (i%2 ? 50:180) : 0;
        e[i]=up10(100*(permit+qualify+delay)+rate*offsets[i]);
        if (!i && !e[i]) e[i]=10;
    }
    unsigned edge=0;
    observer o=begin_observation(1);
    for (int us=-2000;us<=2000;us+=10) {
        if (edge<6 && us>=e[edge]) edge++;
        if (!observe(&o,(observation){1,us,true,us>=permit,(edge&1)!=0})) return false;
    }
    return current_evidence(&o,1,2000) && current_evidence(&o,1,2009)
        && !current_evidence(&o,1,2010);
}

int main(void) {
    const int a[]={0,350,550,1510,1710,2060};
    const int b[]={0,350,550,1180,1680,2030};
    const int *own=REVISED?b:a, *other=REVISED?a:b;
    if (REVISED) search();
    int all=0, ok=0, base=0, cross=0;
    for (int p=0;p<=50;p++) for (int q=0;q<=50;q++)
    for (int rate=99;rate<=101;rate++) for (int bits=0;bits<64;bits++) {
        bool accepted=frame(p,q,rate,bits,own);
        ok+=accepted;
        if (p+q<=50) { assert(accepted); base++; }
        cross+=frame(p,q,rate,bits,other);
        all++;
    }
    printf("%s: %d/%d split-delay starts, including %d with combined delay at most 50 us. Other format accepted %d.\n",
        REVISED?"Revised":"Original",ok,all,base,cross);
    assert(!cross && all==499392 && base==254592);
    assert(REVISED ? ok==all : ok<all);
    assert(frame(50,50,101,63,own)==(bool)REVISED);
    return 0;
}
