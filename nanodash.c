#include "hb_raw_surface.h"
#include "hb_sdk.h"
#include <stdint.h>

/* Landscape game coordinates, rotated onto the portrait framebuffer. */
#define W 432
#define H 240
#define GROUND 190
#define PLAYER_X 68
#define SIZE 22
#define Q 256
#define STEP_US 16000u

static int yq, velocity, distance_q, laps, state, was_down;
static uint32_t last_us, accumulated;
static const int obstacles[] = {0, 120, 222, 366, 454, 590, 724, 830};
#define PERIOD 1000
#define COUNT ((int)(sizeof obstacles / sizeof obstacles[0]))

static void rect(int x, int y, int w, int h, uint32_t c)
{
    hb_raw_fill_rect(H - y - h, x, h, w, c);
}

static void reset(void)
{
    yq = (GROUND - SIZE) * Q;
    velocity = 0;
    distance_q = 0;
    laps = 0;
    accumulated = 0;
}

static int spike_x(int i, int cycle)
{
    return W + obstacles[i] + cycle * PERIOD - distance_q / Q;
}

static void step(void)
{
    int floor_q = (GROUND - SIZE) * Q;
    distance_q += 640; /* 156.25 pixels per second */
    velocity += 96;
    yq += velocity;
    if (yq >= floor_q) { yq = floor_q; velocity = 0; }
    int y = yq / Q;
    int cycle = (distance_q / Q) / PERIOD;
    for (int c = cycle - 1; c <= cycle; ++c) {
        if (c < 0) continue;
        for (int i = 0; i < COUNT; ++i) {
            int x = spike_x(i, c);
            /* Narrow hitbox near the middle of each triangular spike. */
            if (PLAYER_X + SIZE - 3 > x + 5 && PLAYER_X + 3 < x + 19 &&
                y + SIZE - 3 > GROUND - 19 && y + 3 < GROUND) {
                state = 2;
                return;
            }
        }
    }
    /* Keep arithmetic bounded after long sessions. */
    if (distance_q >= PERIOD * Q) {
        distance_q -= PERIOD * Q;
        if (laps < 999) ++laps;
    }
}

static const uint16_t digits[10] = {
    0x7b6f,0x2492,0x73e7,0x79e7,0x49ed,
    0x79cf,0x7bcf,0x4927,0x7bef,0x79ef
};
static void number(int n, int x, int y)
{
    int rev = 0, count = 0;
    do { rev = rev * 10 + n % 10; n /= 10; ++count; } while (n && count < 5);
    while (count--) {
        int d = rev % 10;
        rev /= 10;
        uint16_t bits = digits[d];
        for (int r = 0; r < 5; ++r)
            for (int col = 0; col < 3; ++col)
                if (bits & (1u << (14 - r * 3 - col)))
                    rect(x + col * 2, y + r * 2, 2, 2, 0xe8f7ff);
        x += 8;
    }
}

static void draw(void)
{
    hb_raw_fill(0x101b32);
    for (int x = -(distance_q / Q % 48); x < W; x += 48) {
        rect(x, 30, 1, 160, 0x1b2c45);
        rect(x, 48, 48, 1, 0x1b2c45);
        rect(x, 96, 48, 1, 0x1b2c45);
        rect(x, 144, 48, 1, 0x1b2c45);
    }
    rect(0, GROUND, W, H - GROUND, 0x203f58);
    rect(0, GROUND, W, 3, 0x45e2c0);
    for (int x = -(distance_q / Q % 20); x < W; x += 20)
        rect(x, GROUND + 10, 10, 2, 0x32728a);
    for (int c = -1; c <= 0; ++c) {
        for (int i = 0; i < COUNT; ++i) {
            int x = spike_x(i, c);
            if (x < -24 || x >= W) continue;
            for (int row = 0; row < 24; ++row) {
                int width = 2 + row * 22 / 24;
                rect(x + (24 - width) / 2, GROUND - 24 + row, width, 1, 0xff667d);
            }
        }
    }
    int y = yq / Q;
    rect(PLAYER_X, y, SIZE, SIZE, state == 2 ? 0xff667d : 0xffcb55);
    rect(PLAYER_X + 4, y + 4, SIZE - 8, SIZE - 8, 0x9e5a29);
    rect(PLAYER_X + 7, y + 7, SIZE - 14, SIZE - 14, 0xffe595);
    number(laps * (PERIOD / 10) + distance_q / (Q * 10), 12, 10);
    if (state != 1) {
        /* Center play/retry indicator. */
        rect(205, 82, 42, 36, 0x203f58);
        for (int col = 0; col < 14; ++col)
            rect(218 + col, 92 + col / 2, 1, 16 - col, 0x45e2c0);
    }
}

void hb_raw_init(int w, int h)
{
    (void)w; (void)h;
    reset(); state = 0; was_down = 0;
    last_us = hb_time_uptime_us();
    draw();
}

void hb_raw_frame(const hb_spoint_t *touch)
{
    uint32_t now = hb_time_uptime_us();
    uint32_t delta = now - last_us;
    last_us = now;
    int pressed = touch->down && !was_down;
    was_down = touch->down;
    if (pressed) {
        if (state != 1) { reset(); state = 1; }
        if (velocity == 0 && yq == (GROUND - SIZE) * Q) velocity = -2150;
    }
    if (state == 1) {
        if (delta > 100000u) delta = 100000u;
        accumulated += delta;
        while (accumulated >= STEP_US && state == 1) {
            accumulated -= STEP_US;
            step();
        }
    }
    draw();
}
