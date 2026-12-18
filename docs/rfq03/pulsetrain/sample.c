#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "receiver.h"

static double volts[406];
static int observe_case(double threshold) {
    observer o=begin_observation(1);
    for(int i=0;i<=400;i++){
        int t=i*10-2000;
        if(!observe(&o,(observation){1,t,true,t>=50,volts[i]>=threshold}))return 0;
    }
    assert(!current_evidence(&o,1,2010));
    return current_evidence(&o,1,2000)&&current_evidence(&o,1,2009);
}
int main(void){
    int pf,count=0;
    char name[24];
    puts("pin_pF\tcase\tadmitted_of_101\tat_800mV\tat_60pct\tminimum_1870_to_2000_V\tdecision_V");
    while(scanf("%d%23s",&pf,name)==2){
        assert(pf==1052 || pf==1152);
        double smallest=3.05;
        for(int k=0;k<=405;k++){
            assert(scanf("%lf",&volts[k])==1 && isfinite(volts[k]));
            if(k>=387 && k<=400 && volts[k]<smallest)smallest=volts[k];
        }
        int admitted=0;
        for(int t=0;t<=100;t++)admitted+=observe_case(.750+.015*t);
        int witness=observe_case(.800), threshold=observe_case(1.800);
        if(!strcmp(name,"true"))assert(admitted==101 && threshold && witness);
        if(!strcmp(name,"missing"))assert(!admitted && !threshold && !witness);
        if(!strcmp(name,"four"))assert(admitted>0 && witness && !threshold);
        if(!strcmp(name,"earlier132"))assert(threshold);
        if(!strcmp(name,"single82"))assert(admitted==0 && volts[400]<.75);
        printf("%d\t%s\t%d\t%d\t%d\t%.5f\t%.5f\n",pf,name,admitted,witness,threshold,smallest,volts[400]);
        count++;
    }
    assert(feof(stdin) && count==30);
}
