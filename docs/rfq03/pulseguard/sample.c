/* Exercise the actual two offline observers on the same five analog traces. */
#include "receiver.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static int end, length;
static double samples[406][5];

static void load(void) {
    char header[512];
    assert(fgets(header, sizeof header, stdin));
    char names[6][16];
    assert(sscanf(header,"%15s %15s %15s %15s %15s %15s",
        names[0],names[1],names[2],names[3],names[4],names[5])==6);
    const char *want[]={"time","v(a)","v(b)","v(c)","v(d)","v(e)"};
    for (int j=0; j<6; ++j) assert(!strcmp(names[j],want[j]));
    int index=0;
    double old=-1, a[5]={0}, t, b[5];
    while (scanf("%lf%lf%lf%lf%lf%lf",&t,b,b+1,b+2,b+3,b+4)==6) {
        t *= 1e6;
        assert(isfinite(t) && (old<0 ? t==0 : t>old && t-old<.050001));
        for(int j=0;j<5;++j) assert(isfinite(b[j]) && b[j]>=0 && b[j]<3.05);
        if(index<=405 && t+1e-8>=index*10) {
            double x = (index*10-old)/(t-old);
            for(int j=0;j<5;++j) samples[index][j]=a[j]+(b[j]-a[j])*x;
            index++;
        }
        old=t;
        memcpy(a,b,sizeof a);
    }
    assert(feof(stdin) && index==406 && fabs(old-4050)<1e-6);
}

static bool admitted(int column, double threshold, bool witness) {
    const int edges[3][6]={{120,500,670,1330,1980,2020},
        {150,760,1220,1580,1930,1970},{150,760,1220,1580,1930,end}};
    observer o=begin_observation(1);
    bool last=false, accepted=false;
    int n=0;
    for(int i=0; i<=405; i++) {
        int us=i*10-2000;
        bool high=samples[i][column]>=threshold;
        if (high!=last) {
            if(witness && column<3) assert(n<6 && edges[column][n]==us);
            ++n;
            last=high;
        }
        bool good=observe(&o,(observation){1,us,true,us>=50,high});
        if(us==2000) {
            accepted=good && current_evidence(&o,1,2000) && current_evidence(&o,1,2009);
            assert(!current_evidence(&o,1,2010));
        }
    }
    if(witness) {
        assert(n==(column<3 ? 6 : 4));
        assert(o.failed);
    }
    return accepted;
}

int main(int argc, char **argv) {
    int pf = 0;
    assert(argc==3 && sscanf(argv[1],"%d",&pf)==1 && sscanf(argv[2],"%d",&length)==1);
    assert((pf==1052 || pf==1152) && (length==22 || length==40 || length==72));
    end = length==22 ? 2000 : length==72 ? 2050 : pf==1052 ? 2010 : 2020;
    load();
    int counts[5]={0};
    for(int i=0;i<=100;++i)
        for(int column=0;column<5;++column)
            counts[column]+=admitted(column,.750+.015*i,false);
    for(int column=0;column<5;++column) {
        bool expected=LONG_FIRST ? (column==2 && length!=22) : column==0;
        assert(admitted(column,.8,true)==expected);
        assert(expected ? counts[column]>0 : counts[column]==0);
    }
    printf("%d\t%d\t%s\t%d\t%d\t%d\t%d\t%d\t%.5f\t%.5f\t%.5f\n",pf,length,LONG_FIRST ? "U612":"U593",
        counts[0],counts[1],counts[2],counts[3],counts[4],
        samples[400][0],samples[400][1],samples[400][2]);
}
