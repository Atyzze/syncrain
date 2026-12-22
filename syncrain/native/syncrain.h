/* The native wallpaper (syncrain/native/): what its parts share. wallpaper.c says what it is. */
#ifndef SYNCRAIN_H
#define SYNCRAIN_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

struct wl_display;
struct wl_surface;

/* ------------------------------------------------------------------ the scene (scene.c)
 * Everything a frame needs that never changes, prepared by the Python launcher (syncrain/native.py)
 * from the same code the GTK host uses: the shader sources, the textures' pixels, the uniforms set
 * once. It arrives as a memfd and is unmapped once it is on the graphics card. */

enum program { PROGRAM_STATE, PROGRAM_FIELD, PROGRAM_GLYPHS, PROGRAM_BLUR, PROGRAM_COMPOSITE, PROGRAM_SNOW, PROGRAM_COUNT };
/* The vertex shaders the programs share (renderer.py, VERTEX): one triangle over everything, the
 * grid's cells, the blur's triangle with its weights, a square around each snowflake. */
enum vertex { VERTEX_FULLSCREEN, VERTEX_CELLS, VERTEX_TAPS, VERTEX_FLAKES, VERTEX_COUNT };
/* The textures every frame reads, in the order a frame binds them (renderer.py, STATIC_TEXTURES). */
enum texture { TEXTURE_ATLAS, TEXTURE_TABLE, TEXTURE_WORDS, TEXTURE_LOGO, TEXTURE_BG, TEXTURE_MASK, TEXTURE_COUNT };
enum filter { FILTER_NEAREST, FILTER_LINEAR, FILTER_MIP };
enum keep { KEEP_NONE, KEEP_LOGO, KEEP_MASK };

struct blob {
	const char *data;
	size_t size;
};

struct texture_source {
	bool set;
	int width, height;
	enum filter filter;
	struct blob pixels;
};

#define UNIFORM_VALUES 64
#define SNOW_LAYERS 4

struct uniform_source {
	enum program program;
	char name[40];
	char kind[4];                       /* i, ui, f, f2, f3, f4 or f4v */
	int count;
	double value[UNIFORM_VALUES];
	long long integer[UNIFORM_VALUES];
};

struct scene {
	char describe[160];                 /* "syncrain build <N> (stream <id>)" */
	long long epoch0;
	int cols;
	enum keep keep;                     /* which cells the hidden words keep clear */
	double logo_size, drift, mask_bbox[4];
	int bg_width, bg_height;            /* 0 without a background image */
	double snow_cell[SNOW_LAYERS];      /* each snow layer's cell, in 1/1080 of the height; none: no snow */
	int snow_layers;
	double lock_rest;                   /* the lock screen's rest after this many seconds; 0: never */
	struct blob vertex[VERTEX_COUNT], fragment[PROGRAM_COUNT];
	struct texture_source texture[TEXTURE_COUNT];
	struct uniform_source *uniform;
	int uniforms;
	char *kwin_script;                  /* the KWin script, "@SERVICE@" still to fill in */
	char **fallback;                    /* the GTK host's command line, or NULL */
	char *sources;                      /* the shaders' sources, kept by scene_drop_pixels, or NULL */
	void *map;
	size_t map_size;
};

const char *scene_program_name(enum program program);
bool scene_load(struct scene *scene, int fd, char *why, size_t why_size);
void scene_unmap(struct scene *scene);  /* the sources and pixels, once they are on the card */
/* The pixels, once they are on the card: the map goes, the shaders' sources (tens of KiB) and the
 * uniforms stay, so OpenGL can be made anew (render_renew) from them and the card's textures.
 * false (out of memory): the scene is as scene_unmap leaves it. */
bool scene_drop_pixels(struct scene *scene);

/* ------------------------------------------------------------------ arithmetic (timing.c)
 * Every value here must equal what the Python host computes (renderer.py, engine.py, pacing.py),
 * double for double, so the same moment draws the same frame; tests/native compares them. */

double c_strtod(const char *s, char **end);   /* strtod in the C locale, whatever the process's */
double py_floordiv(double x, double y);   /* Python's float // */
double py_round(double x);                /* Python's round(): halves to even */

struct geometry {
	int width, height, cols, rows, qw, qh;
	double cell, col0, scale;
	double keep[4], bg_scale[2], bg_offset[2], sigma, step_h[2], step_v[2];
	double flakes[SNOW_LAYERS * 4];     /* engine.flake_grid: the squares the snow is looked for in */
	int flake_squares;
};

/* scale: of the screen's own pixels the viewport is drawn at (--scale below 1), so the smallest cell
 * is the screen's 12 pixels at any scale (engine.geometry) */
void geometry_compute(struct geometry *g, const struct scene *scene, int width, int height, double scale);
void split_time(double unix_seconds, long long epoch0, uint32_t *seconds, float *fraction);
int64_t monotonic_us(void);
double monotonic_s(void);
double realtime_s(void);

struct pacer {
	double period;
	bool has_target;
	double target;                      /* the refresh the frame being asked for is drawn for */
	double shift;                       /* microseconds added to the lead by what was reported */
	bool has_settled;
	double settled_after;               /* frames drawn for refreshes up to this one predate the last nudge */
};

void pacer_init(struct pacer *p, double fps);
int pacer_step(const struct pacer *p, double refresh);
double pacer_lead(const struct pacer *p, double refresh);
void pacer_shown(struct pacer *p, double target, double presented, double refresh);
double pacer_plan(struct pacer *p, double now, double refresh, double vblank);
void pacer_restart(struct pacer *p);

int spacing(const double *presented, int n, double refresh, int *steps);
double steady(const double *delays, int n);

/* ------------------------------------------------------------------ the passes (passes.c)
 * On whatever OpenGL context is current; a `struct passes` belongs to the context it was made in. */

struct passes;

bool passes_load_gl(void *(*address)(const char *name), char *why, size_t why_size);   /* once */
void passes_gl_version(int *major, int *minor, const char **renderer);
/* The programs and textures; `scene` must outlive it, its sources and pixels only this call. */
struct passes *passes_create(const struct scene *scene, bool es, char *why, size_t why_size);
/* One viewport (x, y, w, h, origin bottom-left) of framebuffer `out`. */
void passes_draw(struct passes *p, double unix_time, unsigned out, int x, int y, int w, int h);
void passes_draw_scaled(struct passes *p, double unix_time, unsigned out, int w, int h, double scale);
/* The scene's textures as the card holds them, level 0, width * height * 4 bytes each, rows in the
 * order they were uploaded: into pixels[t] (malloc'd; the caller frees them). false: none kept. */
bool passes_read_textures(struct passes *p, void *pixels[TEXTURE_COUNT]);
void passes_destroy(struct passes *p);

/* ------------------------------------------------------------------ drawing (render.c) */

struct gl_info {
	bool es;
	int major, minor;
	char renderer[160];
	char egl[160];
};

struct render_surface;

/* EGL and OpenGL with no surface yet, the programs compiled, the textures uploaded: whatever cannot
 * work here fails before a screen is covered. */
bool render_init(struct wl_display *display, const struct scene *scene, char *why, size_t why_size);
void render_info(struct gl_info *info);
struct render_surface *render_surface_create(struct wl_surface *surface, int width, int height,
                                             char *why, size_t why_size);
void render_surface_resize(struct render_surface *rs, int width, int height);
void render_surface_destroy(struct render_surface *rs);
/* Draws the frame for `unix_time` into the surface's back buffer (at `scale` of its size, blown up,
 * below 0.999); the caller then asks for the compositor's callbacks and calls render_swap, which
 * says whether the frame went to the compositor (false: nothing was committed; the EGL error is in
 * *error). */
/* false when this surface could not be made current (error: EGL's): nothing was drawn, so nothing
 * is to be swapped */
bool render_frame(struct render_surface *rs, double unix_time, double scale, unsigned *error);
bool render_swap(struct render_surface *rs, unsigned *error);
/* Everything EGL holds given back (eglTerminate) and made anew on the same Wayland surfaces, from
 * `scene`'s kept sources and the textures read back from the card. NVIDIA's driver (615.71.09,
 * 615.78.08) keeps about 16 bytes for every sync object it makes, never freed until eglTerminate,
 * and it makes them inside eglSwapBuffers. RENEW_KEPT: nothing was touched (why says what failed);
 * RENEW_LOST: torn down and not made again, nothing can be drawn. */
enum renew { RENEW_DONE, RENEW_KEPT, RENEW_LOST };
enum renew render_renew(struct scene *scene, struct render_surface *const *surfaces, int n, char *why,
                        size_t why_size);
void render_shutdown(void);

/* ------------------------------------------------------------------ KWin (kwin.c) */

/* Asks KWin which screens a window covers (syncrain/hidden.py, Watch). */
struct watch;

struct watch *watch_new(void (*on_change)(void));
const char *watch_start(struct watch *w, const char *script_template, bool maximized); /* NULL: running */
void watch_stop(struct watch *w);
void watch_free(struct watch *w);
void watch_retry(struct watch *w);
int watch_fd(const struct watch *w);
void watch_dispatch(struct watch *w);
bool watch_answered(const struct watch *w);
bool watch_hidden(const struct watch *w, const char *screen);
bool is_syncrain_command(char **argv, int argc);

#ifdef __cplusplus
}
#endif

#endif
