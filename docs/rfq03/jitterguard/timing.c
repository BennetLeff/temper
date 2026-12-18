/* Reuse the actual U271 API calls, fault vectors and collision selection. */
int main(int argc, char **argv)
{
    assert(argc == 2);
    stagger = !strcmp(argv[1], "stagger");
    bool seven = !strcmp(argv[1], "seven");
    assert(stagger || seven || !strcmp(argv[1], "six"));
    measuring = true;
    setup(0);
    run_task(END, NULL);
    measuring = false;
    for (unsigned i = 320; i < END; ++i) {
        bool diag = stagger ? i == 950 : (!seven && i == 1167);
        assert(duration[i] == 30 + 448u * hall_at[i] + 336u * diag + 96u * (i == 1000u));
    }
    printf("%s ticks 320..1189 Hall %u short intervals %u\n",argv[1],hall_count,short_count);
    const unsigned wire = (45u * 1000000u + CTRL_I2C_HZ - 1u) / CTRL_I2C_HZ;
    const unsigned cuts[] = {30,31,wire,478,479,911};
    const char *names[] = {"Start","Back","Turn","Stop"};
    unsigned faults = 0;
    puts("us\tjitter\tkey\tseen\tcases\tlatest_first_ticks\tafter_release");
    for (unsigned k = 0; k < sizeof cuts / sizeof *cuts; ++k) {
        time_us = cuts[k];
        begin = 980;
        for (action = CANCEL; action <= STOP_START; ++action)
            for (unsigned offset = 0; offset < PERIOD; ++offset) {
                probe(offset, 0);
                ++faults;
            }
        for (unsigned j = time_us == wire ? 0 : 2; j <= (time_us == wire ? 3u : 2u); ++j)
            for (action = START; action <= STOP; ++action) {
                unsigned count = 0, seen = 0, worst = 0, late = 0;
                for (begin = 900; begin < (time_us == wire && j == 2 ? 1020u : 907u); ++begin)
                    for (unsigned offset = 0; offset < PERIOD; ++offset) {
                        probe(offset, j);
                        ++count;
                        if (!hits) continue;
                        if ((action == START || action == BACK) && first - begin > 100) ++late;
                        ++seen;
                        if (first - begin > worst) worst = first - begin;
                    }
                if (action == STOP || time_us >= 479 || (seven && j < 3 && time_us > 30))
                    assert(seen == count);
                if (action != STOP && (time_us == 30 || (time_us == wire && (j==3 || (stagger && j==2)))))
                    assert(seen == 0);
                if (seven && action == START) assert(!late);
                printf("%u\t%u\t%s\t%u\t%u\t%u\t%u\n",time_us,j,names[action],seen,count,worst,late);
                fflush(stdout);
            }
    }
    printf("Rejected all %u challenged Starts\n",faults);
    return 0;
}
