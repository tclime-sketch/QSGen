/* MIT, QSGen. Persistent capture of the sandbox's private output only.
 * The compositor writes into alternating shared-memory buffers. Publishing
 * swaps a small versioned header, never compresses or copies image files.
 */
#define _GNU_SOURCE
#include <wayland-client.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include "screencopy.h"

struct header {
    char magic[8];
    uint32_t version, width, height, stride, format, flags;
    _Atomic uint64_t sequence;
    uint64_t timestamp;
    uint32_t slot;
    char padding[12];
};
_Static_assert(sizeof(struct header) == 64, "Frame header ABI");
static struct wl_shm *shm;
static struct wl_output *output;
static struct zwlr_screencopy_manager_v1 *manager;
static struct wl_buffer *buffers[2];
static struct header *shared;
static size_t map_size;
static const char *path;
static uint32_t width, height, stride, format, flags, target;
static uint64_t sequence;
static int done, failed;

static void global(void *data, struct wl_registry *registry, uint32_t name,
                   const char *interface, uint32_t version) {
    (void)data;
    if (!strcmp(interface, "wl_shm"))
        shm = wl_registry_bind(registry, name, &wl_shm_interface, 1);
    if (!strcmp(interface, "wl_output") && !output)
        output = wl_registry_bind(registry, name, &wl_output_interface, 1);
    if (!strcmp(interface, "zwlr_screencopy_manager_v1"))
        manager = wl_registry_bind(registry, name, &zwlr_screencopy_manager_v1_interface,
                                   version < 3 ? version : 3);
}
static void removed(void *data, struct wl_registry *registry, uint32_t name) {
    (void)data; (void)registry; (void)name;
}
static const struct wl_registry_listener registry_listener = {global, removed};

static void make_buffers(void) {
    if (shared && shared->width == width && shared->height == height
        && shared->stride == stride && shared->format == format) return;
    if (!width || !height || width > 8192 || height > 8192 || stride < width*4
        || stride > 8192*8) exit(5);
    for (int i=0; i<2; ++i) if (buffers[i]) wl_buffer_destroy(buffers[i]);
    if (shared) munmap(shared, map_size);
    char *temporary;
    if (asprintf(&temporary, "%s.new", path) < 0) exit(5);
    int fd = open(temporary, O_RDWR|O_CREAT|O_TRUNC|O_CLOEXEC|O_NOFOLLOW, 0600);
    map_size = 64+(size_t)stride*height*2;
    if (fd < 0 || ftruncate(fd, map_size)) exit(5);
    shared = mmap(NULL, map_size, PROT_READ|PROT_WRITE, MAP_SHARED, fd, 0);
    if (shared == MAP_FAILED) exit(5);
    memset(shared, 0, 64);
    memcpy(shared->magic, "QSGFRAME", 8);
    shared->version=1; shared->width=width; shared->height=height;
    shared->stride=stride; shared->format=format;
    struct wl_shm_pool *pool = wl_shm_create_pool(shm, fd, map_size);
    for (int i=0; i<2; ++i)
        buffers[i] = wl_shm_pool_create_buffer(pool, 64+(size_t)i*stride*height,
                                               width,height,stride,format);
    wl_shm_pool_destroy(pool);
    close(fd);
    if (rename(temporary,path)) exit(5);
    free(temporary);
}

static void buffer(void *data, struct zwlr_screencopy_frame_v1 *frame,
                   uint32_t fmt,uint32_t w,uint32_t h,uint32_t s) {
    (void)data;
    format=fmt; width=w; height=h; stride=s;
    if (zwlr_screencopy_frame_v1_get_version(frame)<3) {
        make_buffers();
        zwlr_screencopy_frame_v1_copy(frame,buffers[target]);
    }
}
static void frame_flags(void *data, struct zwlr_screencopy_frame_v1 *frame,uint32_t value) {
    (void)data; (void)frame; flags=value;
}
static void ready(void *data, struct zwlr_screencopy_frame_v1 *frame,
                  uint32_t hi,uint32_t lo,uint32_t ns) {
    (void)data; (void)frame;
    atomic_store_explicit(&shared->sequence,++sequence,memory_order_release);
    shared->flags=flags; shared->slot=target;
    shared->timestamp=(((uint64_t)hi<<32)|lo)*1000000000ULL+ns;
    atomic_store_explicit(&shared->sequence,++sequence,memory_order_release);
    target=1-target; done=1;
}
static void failure(void *data, struct zwlr_screencopy_frame_v1 *frame) {
    (void)data; (void)frame; failed=1; done=1;
}
static void damage(void *data, struct zwlr_screencopy_frame_v1 *frame,
                   uint32_t x,uint32_t y,uint32_t w,uint32_t h) {
    (void)data; (void)frame; (void)x; (void)y; (void)w; (void)h;
}
static void dmabuf(void *data, struct zwlr_screencopy_frame_v1 *frame,
                   uint32_t fmt,uint32_t w,uint32_t h) {
    (void)data; (void)frame; (void)fmt; (void)w; (void)h;
}
static void buffer_done(void *data, struct zwlr_screencopy_frame_v1 *frame) {
    (void)data;
    make_buffers();
    zwlr_screencopy_frame_v1_copy(frame,buffers[target]);
}
static const struct zwlr_screencopy_frame_v1_listener frame_listener = {
    .buffer=buffer, .flags=frame_flags, .ready=ready, .failed=failure,
    .damage=damage, .linux_dmabuf=dmabuf, .buffer_done=buffer_done,
};
int main(int argc,char **argv) {
    if (argc != 2) return 2;
    path=argv[1];
    struct wl_display *display=wl_display_connect(NULL);
    if (!display) return 3;
    struct wl_registry *registry=wl_display_get_registry(display);
    wl_registry_add_listener(registry,&registry_listener,NULL);
    if (wl_display_roundtrip(display)<0 || !shm || !output || !manager) return 4;
    while (!failed) {
        struct timespec begin,end;
        clock_gettime(CLOCK_MONOTONIC,&begin);
        done=0; flags=0;
        struct zwlr_screencopy_frame_v1 *frame=
            zwlr_screencopy_manager_v1_capture_output(manager,0,output);
        zwlr_screencopy_frame_v1_add_listener(frame,&frame_listener,NULL);
        while (!done) if (wl_display_dispatch(display)<0) return 6;
        zwlr_screencopy_frame_v1_destroy(frame);
        clock_gettime(CLOCK_MONOTONIC,&end);
        long elapsed=(end.tv_sec-begin.tv_sec)*1000000000L+end.tv_nsec-begin.tv_nsec;
        long remaining=16666667L-elapsed;
        if (remaining>0) nanosleep(&(struct timespec){.tv_nsec=remaining},NULL);
    }
    return 7;
}
