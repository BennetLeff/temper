/* Allow an adversarial read to choose either a busy producer or an ineligible
 * Hall frame. For clean Start this is stronger than U271's collision rule. */
int main(int argc,char **argv)
{
    assert(argc == 2);
    max_age = !strcmp(argv[1],"frame") ? 0 : !strcmp(argv[1],"grace") ? 1 : 2;
    stagger = measuring = true;
    setup(0);
    run_task(END,NULL);
    measuring = false;
    assert(hall_count == 183 && short_count == 45);
    for(unsigned t=320;t<END;++t)
        assert(duration[t]==30+448u*hall_at[t]+336u*(t==950)+96u*(t==1000));
    printf("schedule %s\n",argv[1]);
    const unsigned wire=(45u*1000000u+CTRL_I2C_HZ-1)/CTRL_I2C_HZ;
    const unsigned cuts[]={30,31,wire,478,479,815};
    unsigned faults=0;
    const char *name[]={"Start","Back","Turn","Stop"};
    puts("read_us\tjitter\tkey\tseen\tcases\tlatest_ticks");
    for (unsigned k=0;k<sizeof cuts/sizeof *cuts;++k) {
        time_us=cuts[k];
        begin=980;
        for (action=CANCEL;action<=STOP_START;++action)
            for(unsigned off=0;off<PERIOD;++off) {
                probe(off,0);
                ++faults;
            }
        bool full=time_us==wire || time_us==479;
        for(action=START; action<=(full?STOP:START);++action)
            for(unsigned j=0;j<=(full?2u:0u);++j) {
                unsigned count=0, seen=0, worst=0;
                unsigned length=full&&action==START&&!j ? 120 : 19;
                for(begin=900;begin<900+length;++begin)
                    for(unsigned off=0;off<PERIOD;++off) {
                        probe(off,j);
                        ++count;
                        if (!hits) continue;
                        ++seen;
                        unsigned delay=first-begin;
                        if (action==START) assert(delay>=15 && delay<=100);
                        if (delay>worst) worst=delay;
                    }
                if (action==STOP || action==BACK || action==TURN)
                    assert(seen==((action!=STOP && j==2 && time_us==wire)?0u:count));
                if (action==START && max_age==0 && (j || time_us<=478)) assert(!seen);
                printf("%u\t%u\t%s\t%u\t%u\t%u\n",time_us,j,name[action],seen,count,worst);
                fflush(stdout);
            }
    }
    if (!max_age) {
        align_phase = true;
        action = START;
        for (unsigned us=479;us<=815;us+=336) {
            time_us=us;
            unsigned scheduled_hits=0,max_delay=0;
            for(begin=900;begin<1020;++begin)
                for(unsigned off=0;off<PERIOD;++off) {
                    probe(off,2);
                    assert(hits==1 && first-begin>=15 && first-begin<=100);
                    if (first-begin>max_delay) max_delay=first-begin;
                    scheduled_hits+=hits;
                }
            printf("aligned_us\t%u\t%u\t1200\t%u\n",us,scheduled_hits,max_delay);
        }
    }
    assert(faults==300);
    printf("Rejected %u challenged Starts.\n",faults);
}
