#include <stdio.h>
#include <stdlib.h>

static volatile int frame_sink;

__attribute__((noinline))
int fact(int n)
{
    volatile int local = n;
    frame_sink += local;

    if (n <= 1) {
        return 1;
    }

    return n * fact(n - 1);
}

int main(int argc, char **argv)
{
    int n = 3;

    if (argc > 1) {
        n = atoi(argv[1]);
    }

    printf("fact(%d) = %d\n", n, fact(n));
    return 0;
}
