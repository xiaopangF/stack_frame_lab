#include <stdio.h>
#include <stdlib.h>

static volatile int fib_sink;

__attribute__((noinline))
int fib(int n)
{
    volatile int marker = n * 10;

    if (n <= 2) {
        fib_sink += marker;
        return 1;
    }

    int a = fib(n - 1);
    int b = fib(n - 2);
    int result = a + b;

    fib_sink += marker + result;
    return result;
}

int main(int argc, char **argv)
{
    int n = 4;

    if (argc > 1) {
        n = atoi(argv[1]);
    }

    printf("fib(%d) = %d\n", n, fib(n));
    return 0;
}
