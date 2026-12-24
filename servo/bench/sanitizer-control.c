// A deliberate use after free, to prove that a sanitizer run would notice one. Load it with
// LD_PRELOAD into a build made with replay_servo.py --sanitizer asan:
//
//     clang -g -shared -fPIC -o .runs/control.so servo/bench/sanitizer-control.c
//     ASAN_OPTIONS=verify_asan_link_order=0 LD_PRELOAD=$PWD/.runs/control.so python3 scripts/servo_fuzz.py ...
//
// It copies freed memory from inside the browser, through the sanitizer's own malloc and memcpy.
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void *run(void *unused) {
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    char buffer[32], *freed = malloc(32);
    // Let the browser start, but come before a fuzz page is done. A WPT run needs about 2500.
    char *delay = getenv("CONTROL_DELAY_MS");
    usleep((delay ? atoi(delay) : 100) * 1000);
    free(freed);
    copy(buffer, freed, 32);
    write(2, buffer, 1);
    return unused;
}

__attribute__((constructor)) static void start(void) {
    pthread_t thread;
    pthread_create(&thread, 0, run, 0);
}
