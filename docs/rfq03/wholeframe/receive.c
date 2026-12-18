#include "receiver.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    for(int k=0;k<3;k++) {
        int pass=0;
        for(int i=0;i<202;i++){
            int edge[5],n=0;
            for(int j=0;j<5;j++)assert(scanf("%d",edge+j)==1);
            observer o=begin_observation(17);
            for(int t=-2000;t<=2000;t+=10){
                if(n<5 && edge[n]==t)n++;
                if(!observe(&o,(observation){17,t,true,t>=50,n%2}))break;
            }
            pass+=current_evidence(&o,17,2009);
            assert(!current_evidence(&o,17,2010));
        }
        printf("%s %s %d/202 admitted.\n",CHECK?"Revised":"U644",
               k==0?"intact":k==1?"U652":"retimed",pass);
        assert(pass==(CHECK && k==1?0:202));
    }
    char token;
    assert(scanf(" %c",&token)==EOF);
}
