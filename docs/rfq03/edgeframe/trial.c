#include "fixtures.h"
#include <string.h>

static observation trace[COUNT];
static bool accepted(void){return replay(trace,COUNT,1);}
static void edges(const int *e) {
    for(int i=0;i<COUNT;i++) {
        int us=(i-FIRST)*10;
        unsigned k=0;
        while(k<5 && us>=e[k]) k++;
        trace[i]=sample(us,k%2!=0);
    }
}
static void timing(void) {
    const int nominal[]={0,350,550,1510,1710};
    unsigned runs=0;
    for(int start=0;start<=50;start++)
        for(int speed=99;speed<=101;speed++)
            for(int k=0;k<32;k++) {
                int e[5];
                for(int j=0;j<5;j++) {
                    int late=(k>>j)&1;
                    // Delay can differ at every edge. Sample on next 10 us tick.
                    int us100=100*start+nominal[j]*speed+100*late*(j%2 ? 50:180);
                    e[j]=10*((us100+999)/1000);
                    if(j==0 && !e[j]) e[j]=10;
                }
                edges(e);
                assert(accepted());
                runs++;
            }
    printf("%u start, clock and independent edge-delay combinations accepted.\n",runs);
}
static void faults(void) {
    analog(trace,0,1.65);
    assert(accepted());
    assert(!replay(NULL,COUNT,1) && !replay(trace,COUNT-1,1) && !replay(trace,COUNT,2));
    for(int i=0;i<COUNT;i++) {
        observation save=trace[i];
        trace[i].known=false;assert(!accepted());trace[i]=save;
        trace[i].epoch=2;assert(!accepted());trace[i]=save;
        trace[i].us-=10;assert(!accepted());trace[i]=save;
        if(i>=FIRST+5){trace[i].permit=false;assert(!accepted());trace[i]=save;}
    }
    // Every single low-to-high transition. Includes DC levels.
    for(int i=FIRST;i<=COUNT;i++) {
        for(int j=0;j<COUNT;j++)trace[j]=sample((j-FIRST)*10,j>=i);
        assert(!accepted());
    }
    int periodic=0;
    for(int period=2;period<=200;period++)
        for(int width=1;width<period;width++) {
            // A uniform period cannot meet the two disjoint rise windows.
            for(int j=0;j<COUNT;j++) {
                int t=j-FIRST-10;
                trace[j]=sample((j-FIRST)*10,t>=0 && t%period<width);
            }
            assert(!accepted());periodic++;
        }
    printf("401 unknown, 401 epoch and 401 duplicate-time mutations rejected. 196 PERMIT dropouts rejected.\n");
    printf("202 level or single-rise inputs and %d fixed-period inputs rejected.\n",periodic);
}
static void runtime(void) {
    // Changing stuck level at any time after recognition must expire.
    int max_delay=0;
    for(int fault=2000;fault<3710;fault+=10) for(int stuck=0;stuck<2;stuck++) {
        observer o=begin_observation(1);
        for(int us=-2000;us<=fault+1100;us+=10) {
            int pos=(us-100)%1710;
            bool high=us>=100 && (pos<350 || (pos>=550 && pos<1510));
            if(us>=fault) high=stuck;
            bool ok=observe(&o,sample(us,high));
            if (us<fault && us>=2000) {
                assert(ok && current_evidence(&o,1,us));
                assert(!current_evidence(&o,1,us+10));
            }
            if(!ok) {
                assert(us>=fault && !current_evidence(&o,1,us));
                if (us-fault>max_delay)max_delay=us-fault;
                break;
            }
        }
        assert(o.failed);
    }
    printf("342 permanent level faults expired within %d us on the sampled observer. Frozen input expires at 10 us.\n",max_delay);
    // A short well-timed imitation, or loss after the last rising edge, can
    // be indistinguishable up to the decision point.
    edges((int[]){100,450,650,1610,1810});
    assert(accepted());
    puts("Exact imitation and late held-high remain indistinguishable at admission.");
}
int main(int argc,char **argv) {
    assert(argc==2);
    load_waveforms(argv[1]);
    for(int path=0;path<5;path++) {
        int yes=0;
        for(int k=0;k<=100;k++) {
            analog(trace,path,3.3*(0.25+0.005*k));
            yes+=accepted();
        }
        assert(yes==(path<2?101:0));
        printf("SPICE channel %d: %d of 101 thresholds accepted.\n",path,yes);
    }
    timing();faults();runtime();
}
