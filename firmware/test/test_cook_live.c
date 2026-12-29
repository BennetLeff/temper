/* The cook that runs, in memory that the start of the program leaves alone (main/cook_memory_nvs.c, that file itself): only a whole pair counts, and it
 * must lie in that memory. The settings' flash is not used here. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define RTC_NOINIT_ATTR __attribute__((aligned(16))) /* seen by the compiler: a variable without it is not */
#include "../main/cook_memory_nvs.c"

int main(void)
{
    assert(__alignof__(s_live) == 16 && __alignof__(s_live_not) == 16);
    static const uint8_t FILL[] = {0x00, 0xFF, 0x55, 0xA5};
    for (unsigned k = 0; k < sizeof FILL; k++) { /* as the power comes up: anything */
        memset(&s_live, FILL[k], sizeof s_live);
        memset(&s_live_not, FILL[k], sizeof s_live_not);
        assert(cook_live() == 0u);
    }
    const uint64_t w = 0xA123456789ABCDEFull;
    cook_live_set(w);
    assert(cook_live() == w);
    for (unsigned b = 0; b < 64u; b++) { /* one bit lost in either */
        s_live ^= 1ull << b;
        assert(cook_live() == 0u);
        s_live ^= 1ull << b;
        s_live_not ^= 1ull << b;
        assert(cook_live() == 0u);
        s_live_not ^= 1ull << b;
    }
    s_live = w + 1u; /* the reset came between the two */
    assert(cook_live() == 0u);
    cook_live_set(0u);
    assert(cook_live() == 0u);
    puts("cook live: all tests passed");
    return 0;
}
