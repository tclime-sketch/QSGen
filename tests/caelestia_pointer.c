/* Test-only virtual pointer. It connects solely to the sandbox's Wayland socket. */
#define _GNU_SOURCE
#include <wayland-client.h>
#include <xkbcommon/xkbcommon.h>
#include <linux/input-event-codes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/mman.h>
#include <unistd.h>
#include "pointer.h"
#include "keyboard.h"

static struct zwlr_virtual_pointer_manager_v1 *manager;
static struct wl_output *output;
static struct wl_seat *seat;
static struct zwp_virtual_keyboard_manager_v1 *keyboards;

static void global(void *data, struct wl_registry *registry, uint32_t name,
                   const char *interface, uint32_t version) {
    (void)data;
    (void)version;
    if (strcmp(interface, zwlr_virtual_pointer_manager_v1_interface.name) == 0)
        manager = wl_registry_bind(registry, name, &zwlr_virtual_pointer_manager_v1_interface, 2);
    if (!output && strcmp(interface, wl_output_interface.name) == 0)
        output = wl_registry_bind(registry, name, &wl_output_interface, 1);
    if (!seat && strcmp(interface, wl_seat_interface.name) == 0)
        seat = wl_registry_bind(registry, name, &wl_seat_interface, 1);
    if (strcmp(interface, zwp_virtual_keyboard_manager_v1_interface.name) == 0)
        keyboards = wl_registry_bind(registry, name, &zwp_virtual_keyboard_manager_v1_interface, 1);
}
static void removed(void *data, struct wl_registry *registry, uint32_t name) {
    (void)data; (void)registry; (void)name;
}
static const struct wl_registry_listener listener = {global, removed};

static void position(int x, int y) {
    char command[256];
    snprintf(command,sizeof(command),
             "hyprctl eval 'hl.dispatch(hl.dsp.cursor.move({x=%d,y=%d}))' >/dev/null",x,y);
    if (system(command) != 0) exit(6);
}

int main(int argc, char **argv) {
    if (argc != 7 && argc != 8) return 2;
    struct wl_display *display = wl_display_connect(NULL);
    if (!display) return 3;
    struct wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &listener, NULL);
    wl_display_roundtrip(display);
    if (!manager || !keyboards || !seat) return 4;
    struct zwp_virtual_keyboard_v1 *keyboard =
        zwp_virtual_keyboard_manager_v1_create_virtual_keyboard(keyboards, seat);
    struct xkb_context *context = xkb_context_new(XKB_CONTEXT_NO_FLAGS);
    struct xkb_keymap *keymap = xkb_keymap_new_from_names(context, NULL, XKB_KEYMAP_COMPILE_NO_FLAGS);
    char *text = xkb_keymap_get_as_string(keymap, XKB_KEYMAP_FORMAT_TEXT_V1);
    size_t size = strlen(text)+1;
    int fd = memfd_create("qsgen-test-keymap", MFD_CLOEXEC);
    if (fd < 0 || ftruncate(fd,size) != 0 || write(fd,text,size) != (ssize_t)size) return 5;
    zwp_virtual_keyboard_v1_keymap(keyboard, WL_KEYBOARD_KEYMAP_FORMAT_XKB_V1, fd, size);
    close(fd);
    free(text);
    wl_display_roundtrip(display);
    struct zwlr_virtual_pointer_v1 *pointer =
        zwlr_virtual_pointer_manager_v1_create_virtual_pointer_with_output(manager, NULL, output);
    int x=atoi(argv[1]), y=atoi(argv[2]), dx=atoi(argv[3]), dy=atoi(argv[4]);
    int w=atoi(argv[5]), h=atoi(argv[6]);
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    uint32_t base=(uint32_t)(now.tv_sec*1000+now.tv_nsec/1000000);
    printf("SANDBOX_POINTER_COORDINATES %d,%d delta %d,%d extent %d,%d\n",x,y,dx,dy,w,h);
    position(x,y);
    zwlr_virtual_pointer_v1_frame(pointer);
    wl_display_roundtrip(display);
    usleep(100000);
    fflush(stdout);
    system("hyprctl cursorpos");
    if (argc == 8) {
        zwlr_virtual_pointer_v1_destroy(pointer);
        wl_display_roundtrip(display);
        wl_display_disconnect(display);
        return 0;
    }
    /* Focus this surface before applying the modifier, using one persistent
       virtual input client so a device handover cannot reset the modifier. */
    zwlr_virtual_pointer_v1_button(pointer, base+100, BTN_LEFT, WL_POINTER_BUTTON_STATE_PRESSED);
    zwlr_virtual_pointer_v1_frame(pointer);
    wl_display_roundtrip(display);
    zwlr_virtual_pointer_v1_button(pointer, base+110, BTN_LEFT, WL_POINTER_BUTTON_STATE_RELEASED);
    zwlr_virtual_pointer_v1_frame(pointer);
    wl_display_roundtrip(display);
    zwp_virtual_keyboard_v1_key(keyboard, base+120, KEY_LEFTALT, WL_KEYBOARD_KEY_STATE_PRESSED);
    zwp_virtual_keyboard_v1_modifiers(keyboard, 1u << xkb_keymap_mod_get_index(keymap,"Mod1"), 0, 0, 0);
    wl_display_roundtrip(display);
    usleep(100000);
    fflush(stdout);
    system("hyprctl cursorpos");
    zwlr_virtual_pointer_v1_button(pointer, base+220, BTN_LEFT, WL_POINTER_BUTTON_STATE_PRESSED);
    zwlr_virtual_pointer_v1_frame(pointer);
    wl_display_roundtrip(display);
    usleep(100000);
    for (int step=1; step<=10; ++step) {
        position(x+dx*step/10,y+dy*step/10);
        zwlr_virtual_pointer_v1_frame(pointer);
        wl_display_roundtrip(display);
        usleep(20000);
    }
    zwlr_virtual_pointer_v1_button(pointer, base+540, BTN_LEFT, WL_POINTER_BUTTON_STATE_RELEASED);
    zwlr_virtual_pointer_v1_frame(pointer);
    wl_display_roundtrip(display);
    usleep(100000);
    zwp_virtual_keyboard_v1_key(keyboard, base+650, KEY_LEFTALT, WL_KEYBOARD_KEY_STATE_RELEASED);
    zwp_virtual_keyboard_v1_modifiers(keyboard, 0, 0, 0, 0);
    zwp_virtual_keyboard_v1_destroy(keyboard);
    zwlr_virtual_pointer_v1_destroy(pointer);
    wl_display_roundtrip(display);
    wl_display_disconnect(display);
    xkb_keymap_unref(keymap);
    xkb_context_unref(context);
    puts("SANDBOX_VIRTUAL_POINTER_DRAG_SENT");
    return 0;
}
