#ifndef RFQ03_FIXTURES_H
#define RFQ03_FIXTURES_H
#include <stdio.h>
#include <assert.h>
#include "receiver.h"
enum { POINTS=201, FIRST=200, COUNT=401 };
static double volts[POINTS][5];
static void load_waveforms(const char *path) {
    FILE *f=fopen(path,"r");
    assert(f);
    char row[200];
    assert(fgets(row,sizeof row,f));
    for (int i=0;i<POINTS;i++) {
        int us;
        double *v=volts[i];
        assert(fscanf(f,"%d%lf%lf%lf%lf%lf",&us,v,v+1,v+2,v+3,v+4)==6 && us==10*i);
        for (int j=0;j<5;j++) assert(v[j]>=0 && v[j]<=3.3);
    }
    assert(fscanf(f,"%199s",row)==EOF);
    assert(!fclose(f));
}
static observation sample(int us,bool high) {
    return (observation){.epoch=1,.us=us,.known=true,.permit=us>=0,.high=high};
}
static void analog(observation *t,int path,double threshold) {
    for (int i=0;i<COUNT;i++) {
        const int us=(i-FIRST)*10;
        t[i]=sample(us,volts[us<0?0:i-FIRST][path]>=threshold);
    }
}
static inline bool replay(const observation *t,size_t n,uint32_t epoch) {
    observer o=begin_observation(epoch);
    if (!t || n!=COUNT) return false;
    for (size_t i=0;i<n;i++) if (!observe(&o,t[i])) return false;
    return current_evidence(&o,epoch,2000);
}
#endif
