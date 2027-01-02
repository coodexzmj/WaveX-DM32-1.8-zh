// SPDX-License-Identifier: GPL-3.0-or-later
#include "launcher.h"
#include "chrome.h"
#include "fonts.h"
#include "gfx.h"
#include "icons.h"
#include "inbox.h"
#include "preferences.h"	// 1.8.1zh: xbits / xbits_set (the icons' mask and the dock's slots)
#include "route.h"
#include "settings.h"		// (settings_dirty)
#include "ui.h"
#include "zh.h"
#include "language.h"

// ---- apps: pages of 3 x 3 tiles and a dock of four ----
typedef struct {
    ui_text_id_t name_id;
    uint8_t icon;
    color_t color;
    uint8_t id;
} app_t;
// 1.8.1zh (BI4BYF): the grid reworked. The Weather, Repeaters, Clock, Signals, Fox hunt, Scope, Scan and
// Satellites tiles moved into a Tools grid of its own (the same 3 x 3, the A_TOOLSG tile here opens it) together
// with the old Tools list, now "More tools", and the CB radio and the GPS position. FM radio came back to this
// grid. Contacts went into the DV tile's list, first on it; Messages took the dock's Text bubble's place. A tile
// the website's builder hides keeps its bit's meaning: the mask is this grid's order
// 1.8.1zh (this round): the PAGER tile left the grid (Settings > Display & sound > Home icons hides the others);
// the mask's bits follow this grid's order from now on
static const app_t apps[] = {
	{ TXT_APP_DIGITAL, IC_P25, C_PURPLE, A_DV }, { TXT_APP_ZONES, IC_ZONES, C_TEAL, A_ZONES },
	{ TXT_APP_CHANNELS, IC_CHANNELS, C_GREEN, A_CHANNELS }, { TXT_APP_RECENT, IC_RECENT, C_ORANGE, A_RECENT },
	{ TXT_APP_APRS, IC_APRS, C_GREEN, A_APRS }, { TXT_APP_GAMES, IC_GAME, C_GREEN, A_GAME },
	{ TXT_APP_FM, IC_FM, C_PINK, A_FM },	// 1.8.1zh: FM back out of the Tools grid
	{ TXT_APP_IMAGES, IC_IMAGE, C_TEAL, A_IMAGES },	// the website's hide mask keeps its bit (EA7JRS, PR #123: SSTV and SSDV)
	{ TXT_APP_TOOLSG, IC_TOOLS, C_BLUE, A_TOOLSG },	// 1.8.1zh: the Tools grid (Weather, Repeaters, CB, GPS, Clock, Signals, Hunt, Scope, Scan, Satellites, More tools)
};
// the Tools grid: the nine apps that moved out of the main grid, and the old Tools list (renamed More tools) last.
// 1.8.1zh: the CB radio and the GPS position joined it (two pages now)
static const app_t tapps[] = {
	{ TXT_APP_WEATHER, IC_WEATHER, C_CYAN, A_WEATHER }, { TXT_APP_REPEATERS, IC_REPEAT, C_TEAL, A_REPEAT },
	{ TXT_APP_CB, IC_RADIO, C_ORANGE, A_CB }, { TXT_APP_GPS, IC_GPS, C_BLUE, A_GPS },	// 1.8.1zh: CB and the GPS position, in the Tools grid
	{ TXT_APP_CLOCK, IC_RECENT, C_BLUE, A_CLOCK },
	{ TXT_APP_SIGNALS, IC_PAGER, C_ORANGE, A_SIGNALS }, { TXT_APP_HUNT, IC_SCAN, C_RED, A_HUNT },
	{ TXT_APP_SCOPE, IC_SCOPE, C_GREEN, A_SCOPE }, { TXT_APP_SCAN, IC_SCAN, C_RED, A_SCAN },
	{ TXT_APP_SAT, IC_SAT, C_ORANGE, A_SAT },
	{ TXT_APP_TOOLS, IC_TOOLS, C_GRAY, A_TOOLS },	// "More tools": the old Tools list (graph, tone scan, Morse, ...)
};
static const app_t dock0[] = {
	{ TXT_APP_CALL, IC_PHONE, C_GREEN, A_CALL }, { TXT_APP_TEXT, IC_CHAT, C_PURPLE, A_TEXT },	// 1.8.1zh: the built-ins as before (Call, Text)
	{ TXT_APP_RADIO, IC_RADIO, C_BLUE, A_NONE },
	{ TXT_APP_SETUP, IC_SETTINGS, C_GRAY, A_NONE },
};
// 1.8.1zh (this round): a dock slot is the built-in one (0 = untouched: Call, Text, Radio, Settings) or one of the
// desktop icons' functions: the main grid's and the Tools grid's tiles (the candidates below). Kept at
// saved.x[180..183] as index + 1, 0 the built-in one; the home icons' hide mask at saved.x[178..179]
// (x[173..187] were the only free contiguous bytes left by upstream slot(), PIN and the legacy waypoints)
static const app_t dock_cands[] = {
	{ TXT_APP_DIGITAL, IC_P25, C_PURPLE, A_DV }, { TXT_APP_ZONES, IC_ZONES, C_TEAL, A_ZONES },
	{ TXT_APP_CHANNELS, IC_CHANNELS, C_GREEN, A_CHANNELS }, { TXT_APP_RECENT, IC_RECENT, C_ORANGE, A_RECENT },
	{ TXT_APP_APRS, IC_APRS, C_GREEN, A_APRS }, { TXT_APP_GAMES, IC_GAME, C_GREEN, A_GAME },
	{ TXT_APP_FM, IC_FM, C_PINK, A_FM }, { TXT_APP_IMAGES, IC_IMAGE, C_TEAL, A_IMAGES },
	{ TXT_APP_TOOLSG, IC_TOOLS, C_BLUE, A_TOOLSG },
	{ TXT_APP_WEATHER, IC_WEATHER, C_CYAN, A_WEATHER }, { TXT_APP_REPEATERS, IC_REPEAT, C_TEAL, A_REPEAT },
	{ TXT_APP_CB, IC_RADIO, C_ORANGE, A_CB }, { TXT_APP_GPS, IC_GPS, C_BLUE, A_GPS },
	{ TXT_APP_CLOCK, IC_RECENT, C_BLUE, A_CLOCK },
	{ TXT_APP_SIGNALS, IC_PAGER, C_ORANGE, A_SIGNALS }, { TXT_APP_HUNT, IC_SCAN, C_RED, A_HUNT },
	{ TXT_APP_SCOPE, IC_SCOPE, C_GREEN, A_SCOPE }, { TXT_APP_SCAN, IC_SCAN, C_RED, A_SCAN },
	{ TXT_APP_SAT, IC_SAT, C_ORANGE, A_SAT },
	{ TXT_APP_TOOLS, IC_TOOLS, C_GRAY, A_TOOLS },
};
#define NDOCK0 ((int)(sizeof dock0 / sizeof dock0[0]))
#define NCANDS ((int)(sizeof dock_cands / sizeof dock_cands[0]))
static uint8_t dock_cfg[4] = { 0xFF, 0xFF, 0xFF, 0xFF };
static uint32_t user_hide;			// the user's own hide mask over the apps grid (Settings > Home icons), OR'd into the website's
static const app_t *dock_at(int k) { return dock_cfg[k] < NCANDS ? &dock_cands[dock_cfg[k]] : &dock0[k]; }
#define NAPPS ((int)(sizeof apps / sizeof apps[0]))
#define NTOOLS ((int)(sizeof tapps / sizeof tapps[0]))
// The website's builder can leave apps off the app screen: it finds "WXAPPS" in the image and sets the mask after it
// (bit i hides apps[i]). Hidden apps still work from their keys; they are only left off the grid.
static const volatile struct { char magic[8]; uint32_t hide; } appmask = { "WXAPPS", 0 };
static struct {
	int selected, last_page, visible_count;
	uint8_t visible[NAPPS > NTOOLS ? NAPPS : NTOOLS];
	int tools;			// 1.8.1zh: the grid in use (0 the apps, 1 the Tools grid)
} launcher = { .last_page = -1, .visible_count = -1 };
static const app_t *grid_apps(void) { return launcher.tools ? tapps : apps; }
static int grid_n(void) { return launcher.tools ? NTOOLS : NAPPS; }
static void vis_init(void) { int N = grid_n(); launcher.visible_count = 0; for (int i = 0; i < N; i++) if (!((appmask.hide | user_hide) >> i & 1)) launcher.visible[launcher.visible_count++] = (uint8_t)i; if (!launcher.visible_count) { for (int i = 0; i < N; i++) launcher.visible[i] = (uint8_t)i; launcher.visible_count = N; } }
#define NV (launcher.visible_count < 0 ? (vis_init(), launcher.visible_count) : launcher.visible_count)
#define APP(i) grid_apps()[launcher.visible[i]]
#define PAGE 9
#define NPAGES ((NV + PAGE - 1) / PAGE)

// 1.8.1zh (this round): the grid's and the dock's user configuration, shared with the Settings pages
int app_grid_n(void) { return NAPPS; }
const char *app_grid_name(int i) { return ui_tr(apps[i].name_id); }
int app_grid_shown(int i) { return i >= 0 && i < NAPPS && !(user_hide >> i & 1); }
void app_grid_toggle(int i) { if (i >= 0 && i < NAPPS) app_user_hide_set(user_hide ^ (1u << i)); }
void app_grid_show_all(void) { app_user_hide_set(0); }
uint32_t app_user_hide(void) { return user_hide; }
void app_user_hide_set(uint32_t m) { user_hide = m & ((1u << NAPPS) - 1); xbits_set(178, 0, 9, user_hide); settings_dirty(); launcher_reset_selection(); }	// the grid draws again with it
const char *dock_slot_name(int k) { uint8_t v = dock_cfg[k]; return ui_tr(v < NCANDS ? dock_cands[v].name_id : dock0[k].name_id); }
void dock_slot_step(int k, int dir)	// through the candidates and the built-in one (0)
{
	int n = NCANDS + 1, v = dock_cfg[k] < NCANDS ? (int)dock_cfg[k] + 1 : 0;
	v = (v + dir + n) % n;
	dock_cfg[k] = v ? (uint8_t)(v - 1) : 0xFF;
	saved.x[180 + k] = (uint8_t)v;
	settings_dirty();
}
void dock_slot_default(int k) { dock_cfg[k] = 0xFF; saved.x[180 + k] = 0; settings_dirty(); }
void launcher_apply_saved(void)		// 1.8.1zh: the icons' mask and the dock's slots, kept in saved.x[178..183]
{
	uint32_t m = xbits(178, 0, 9) & ((1u << NAPPS) - 1);
	if (m == (1u << NAPPS) - 1) m = 0;	// (all hidden reads as none: the grid shows all anyway)
	user_hide = m;
	for (int k = 0; k < 4; k++) { uint8_t v = saved.x[180 + k]; dock_cfg[k] = v >= 1 && v <= NCANDS ? (uint8_t)(v - 1) : 0xFF; }
	launcher.visible_count = -1;
}

static void tile(int i)
{
	int sel = i == launcher.selected;
	if (i >= NV) {
		// Eric (#93): the tiles 5 px in from the dock's sides, as at the top and bottom; the selected one keeps its
		// colour and white icon, with a ring round it in the theme's ring colour (C_RING: yellow on Outdoor)
		int k = i - NV, cx = 30 + k * 160 / 3, y = 266;
		const app_t *d = dock_at(k);
		color_t c = d->color;
		gfx_tile(cx - 19, y - 1, 38, 38, 10, sel ? 3 : 1, sel ? C_RING : C_GROUP, c, C_GROUP, icons_small[d->icon], 9, 9, ICON_SMALL, C_WHITE);
		return;
	}
	int page = i / PAGE, k = i - page * PAGE;
	int cx = 37 + (k % 3) * 73, y = 27 + (k / 3) * 73;	// rows 73 apart: the page dots get their own line
	color_t under = C_BG, c = APP(i).color, ring = sel ? C_RING : under, row[60];
	int t = sel ? 3 : 1, nb = APP(i).id == A_MSGS ? inbox_unread() : 0;	// EA7JRS: the new messages, a red badge on the corner
	char b[4] = { (char)(nb > 9 ? '9' : '0' + nb), (char)(nb > 9 ? '+' : 0), 0, 0 };
	gfx_item_t bi = { &f_tiny, (int16_t)(cx + 17 - gfx_text_w(&f_tiny, b) / 2), (int16_t)(y - 2), C_WHITE, b };
	const char *name = ui_tr(APP(i).name_id);
	const font_t *nf = (unsigned char)name[0] >= 0x80 ? &f_med : &f_small;	// Chinese names one size up; APRS / CB / FM stay small
	const uint8_t *m = icons_small[APP(i).icon];	// smaller tiles: the 20 px icons (1/3 down) and f_med / f_small names
	// the tile, its ring (Eric, #93), its icon and the badge, a row at a time made in RAM and written once: the page
	// turned, each tile is written over the other page's (no clear first, no icon or badge drawn over it after: no blink)
	for (int j = -4; j < 44; j++) {		// rows from the badge's top (y - 5) to the tile's bottom (y + 43)
		for (int q = 0; q < 60; q++) row[q] = under;
		if (j >= 0) {
			int e = j < 12 ? j : 43 - j < 12 ? 43 - j : 12;
			gfx_round_row_over(row + 5, 44, 12, e, ring);
			if (j >= t && j < 44 - t) { int ei = j - t < 12 - t ? j - t : 43 - t - j < 12 - t ? 43 - t - j : 12 - t; gfx_round_row_over(row + 5 + t, 44 - 2 * t, 12 - t, ei, c); }
			if (j >= 12 && j < 12 + ICON_SMALL)
				for (int q = 0; q < ICON_SMALL; q++) {
					uint8_t v = m[(j - 12) * ((ICON_SMALL + 1) / 2) + q / 2], al = (q & 1) ? (v & 15) : (v >> 4);
					if (al) row[17 + q] = gfx_blend(C_WHITE, c, al);
				}
		}
		if (nb && j < 14) {
			int e = j + 4 < 9 ? j + 4 : 13 - j < 9 ? 13 - j : 9;
			gfx_round_row_over(row + 35, 18, 9, e, C_RED);
			gfx_text_row(row, cx - 27, y - 1 + j, 60, &bi, 1);
		}
		gfx_row(cx - 27, y - 1 + j, row, 60);
	}
	// the name in a box as wide as the slot, painted whole: turning the page writes it over the other page's name
	gfx_text_box(nf, cx - 36, y + 44, 73, nf->h, 36 - gfx_text_w(nf, name) / 2, 0, name, sel ? C_TEXT : C_DIM, under);
}

static void dock_draw(void)
{
	gfx_round(7, 261, 206, 46, 14, C_GROUP, C_BG);	// tile radius 9 + the 5px gap
	for (int k = 0; k < 4; k++) tile(NV + k);
}

// a page of tiles and its dots, each tile painted whole over the page before (an empty slot cleared): turning the page
// leaves the top bar and the dock alone and doesn't clear the screen first (it blinked whole)
static void apps_page(int page)
{
	for (int k = 0; k < PAGE; k++) {
		int i = page * PAGE + k;
		if (i < NV) tile(i);
		else gfx_fill(37 + (k % 3) * 73 - 36, 27 + (k / 3) * 73 - 5, 73, 49 + f_med.h, C_BG);
	}
	for (int p = 0; p < NPAGES; p++)
		gfx_round(SAFE_W / 2 - NPAGES * 6 + p * 12 + 3, 250, 6, 6, 3, p == page ? C_TEXT : C_SEP, C_BG);
}
void apps_draw(void)
{
	int page = launcher.selected < NV ? launcher.selected / PAGE : (launcher.last_page < 0 ? 0 : launcher.last_page);
	gfx_fill(0, 0, SAFE_W, SAFE_H, C_BG);
	status_bar();
	apps_page(page);
	dock_draw();
}


static void dock_run(int k);
void ui_demo_open(int i)
{
	if (i == 999) { ui_open_about(); return; }	// tests: the About screen (EA7JRS)
	if (i == 998) { ui_open_settings_root(); return; }	// tests: Settings
	if (i >= 200 && i < 200 + A_NONE) { open_app(i - 200); return; }	// any app by its number (tests)
	if (i >= 100) {			// a tool: 100 graph, 101 tone scan, 102 Morse, 103 S-meter, 104 waypoints, 105 DTMF, 106 WIRES-X, 107 network, 108 reference, 109 radio check, 110 DMR check
		static const uint8_t t[] = { A_RSSI, A_TONE, A_MORSE, A_SMETER, A_WAYPT, A_DTMF, A_WIRESX, A_NET, A_REF, A_RADIOCHK, A_DMRCHK };
		if (i - 100 < (int)sizeof t) open_app(t[i - 100]);
		return;
	}
	if (i < 0 || i == NAPPS + 2) { ui_open_home(); return; }
	if (i >= NAPPS + 4) return;
	launcher.selected = i;
	if (i >= NAPPS) { dock_run(i - NAPPS); return; }
	open_app(apps[i].id);
}
static void grid_set(int tools)	// 1.8.1zh: the apps grid or the Tools grid (the same 3 x 3 and dock, its own tiles)
{
	launcher.tools = tools; launcher.selected = 0; launcher.last_page = -1; launcher.visible_count = -1;
	apps_draw();
}
// 1.8.1zh (this round): a dock slot runs what it holds (the built-in by default, else the chosen candidate)
static void dock_run(int k)
{
	if (dock_cfg[k] < NCANDS) {	// a desktop icon's function
		int id = dock_cands[dock_cfg[k]].id;
		if (id == A_TOOLSG) { grid_set(1); return; }	// the Tools grid
		open_app((ui_app_t)id);
		return;
	}
	if (k == 2) { ui_open_home(); return; }			// built-ins: Call, Text, Radio (home), Settings
	if (k == 3) { ui_open_settings_root(); return; }
	open_app((ui_app_t)dock0[k].id);
}
void apps_key(int k)
{
	int old = launcher.selected, page = launcher.selected < NV ? launcher.selected / PAGE : (launcher.last_page < 0 ? 0 : launcher.last_page);
	if (k == K_BACK) { if (launcher.tools) { grid_set(0); return; } ui_open_home(); return; }	// 1.8.1zh: back out of the Tools grid to the apps
	if (k == K_OK) {
		if (launcher.selected >= NV) { dock_run(launcher.selected - NV); return; }
		int id = APP(launcher.selected).id;
		if (id == A_TOOLSG) { grid_set(1); return; }	// 1.8.1zh: the Tools grid
		open_app(id);
		return;
	}
	if (k >= K_1 && k <= K_9) {
		int i = page * PAGE + (k - K_1);
		if (i < NV) { launcher.selected = i; open_app(APP(i).id); return; }
	} else if (k == K_0) launcher.selected = page + 1 >= NPAGES ? 0 : (page + 1) * PAGE;
	// UV-32 moves: P1 / P2 left and right through the tiles and the dock; Up / Down a row (the top row's Up and the
	// dock's Down turn the page)
	else if (k == K_P2) launcher.selected = (launcher.selected + 1) % (NV + 4);
	else if (k == K_P1) launcher.selected = (launcher.selected + NV + 3) % (NV + 4);
	else if (k == K_DOWN && launcher.selected < NV) {
		int pg = launcher.selected / PAGE, col = (launcher.selected - pg * PAGE) % 3;
		launcher.selected = launcher.selected + 3 < NV && (launcher.selected + 3) / PAGE == pg ? launcher.selected + 3 : NV + (col > 3 ? 3 : col);
	} else if (k == K_DOWN) launcher.selected = page + 1 >= NPAGES ? 0 : (page + 1) * PAGE;
	else if (k == K_UP && launcher.selected >= NV) {
		int pg = page, c = launcher.selected - NV > 2 ? 2 : launcher.selected - NV, t = pg * PAGE + 6 + c;
		while (t >= NV && t >= pg * PAGE + 3) t -= 3;
		if (t < NV) launcher.selected = t;
	} else if (k == K_UP) {
		int pg = launcher.selected / PAGE;
		if (launcher.selected - pg * PAGE >= 3) launcher.selected -= 3;
		else launcher.selected = pg ? (pg - 1) * PAGE : ((NV - 1) / PAGE) * PAGE;
	}
	int npage = launcher.selected < NV ? launcher.selected / PAGE : page;
	if (launcher.selected < NV) launcher.last_page = npage;
	if (npage != page && launcher.selected < NV) { apps_page(npage); if (old >= NV) tile(old); return; }	// (the tiles only, and the dock's ring if it left it)
	if (old != launcher.selected) { tile(old); tile(launcher.selected); }	// (#93: a tile is drawn whole, its ring or none, so the dock stays)
}


void launcher_reset_selection(void) { launcher.selected = 0; launcher.tools = 0; launcher.visible_count = -1; }
