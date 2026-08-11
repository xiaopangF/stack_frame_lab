#include <emmintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static volatile float sse_sink;

static inline uintptr_t read_rsp(void)
{
    uintptr_t rsp;
    __asm__ volatile("mov %%rsp, %0" : "=r"(rsp));
    return rsp;
}

static inline uint64_t rdtsc(void)
{
    unsigned lo;
    unsigned hi;
    __asm__ volatile("rdtsc" : "=a"(lo), "=d"(hi));
    return ((uint64_t)hi << 32) | lo;
}

__attribute__((noinline))
void abi_probe(const char *tag)
{
    uintptr_t rsp = read_rsp();
    printf("%s: rsp=%p, rsp&0xf=0x%lx\n", tag, (void *)rsp, (unsigned long)(rsp & 0xf));
}

__attribute__((noinline))
void sse_vulnerable(void)
{
    __m128 v = _mm_set_ps1(1.0f);
    __attribute__((aligned(16))) float tmp[4];

    __asm__ volatile("movaps %1, %0" : "=m"(tmp) : "x"(v) : "memory");
    sse_sink += tmp[0];
}

__attribute__((noinline, force_align_arg_pointer))
void sse_force_aligned(void)
{
    __m128 v = _mm_set_ps1(2.0f);
    __attribute__((aligned(16))) float tmp[4];

    __asm__ volatile("movaps %1, %0" : "=m"(tmp) : "x"(v) : "memory");
    sse_sink += tmp[0];
}

__attribute__((noinline))
void call_with_misaligned_stack(void (*fn)(void))
{
    __asm__ volatile(
        "subq $8, %%rsp\n\t"
        "call *%0\n\t"
        "addq $8, %%rsp\n\t"
        :
        : "r"(fn)
        : "memory", "cc", "rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11",
          "xmm0", "xmm1", "xmm2", "xmm3", "xmm4", "xmm5");
}

static void bench(void (*fn)(void), const char *name, int rounds)
{
    uint64_t start = rdtsc();
    for (int i = 0; i < rounds; ++i) {
        fn();
    }
    uint64_t end = rdtsc();
    printf("%s: rounds=%d cycles=%llu cycles/call=%.2f sink=%f\n",
           name,
           rounds,
           (unsigned long long)(end - start),
           (double)(end - start) / rounds,
           sse_sink);
}

static void usage(const char *argv0)
{
    fprintf(stderr, "usage: %s probe|normal|misalign|force|bench [rounds]\n", argv0);
}

int main(int argc, char **argv)
{
    int rounds = 10000000;

    if (argc < 2) {
        usage(argv[0]);
        return 1;
    }

    if (argc > 2) {
        rounds = atoi(argv[2]);
        if (rounds <= 0) {
            fprintf(stderr, "rounds must be positive\n");
            return 1;
        }
    }

    if (strcmp(argv[1], "probe") == 0) {
        abi_probe("from main");
    } else if (strcmp(argv[1], "normal") == 0) {
        sse_vulnerable();
        puts("normal call returned");
    } else if (strcmp(argv[1], "misalign") == 0) {
        puts("calling vulnerable SSE function with intentionally misaligned stack");
        call_with_misaligned_stack(sse_vulnerable);
        puts("misaligned call returned; inspect disassembly if this CPU/compiler tolerated it");
    } else if (strcmp(argv[1], "force") == 0) {
        puts("calling force_align_arg_pointer SSE function with intentionally misaligned stack");
        call_with_misaligned_stack(sse_force_aligned);
        puts("force-aligned call returned");
    } else if (strcmp(argv[1], "bench") == 0) {
        bench(sse_vulnerable, "normal", rounds);
        bench(sse_force_aligned, "force_align_arg_pointer", rounds);
    } else {
        usage(argv[0]);
        return 1;
    }

    return 0;
}
