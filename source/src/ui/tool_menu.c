// SPDX-License-Identifier: GPL-3.0-or-later
#include "support_tools.h"
#include "board.h"
#include "boot.h"
#include "chrome.h"
#include "contacts.h"
#include "draw.h"
#include "fmath.h"
#include "fonts.h"
#include "format.h"
#include "gfx.h"
#include "gps.h"
#include "icons.h"
#include "mini.h"
#include "overlay.h"
#include "preferences.h"
#include "radio.h"
#include "rf.h"
#include "route.h"
#include "settings.h"
#include "ui.h"
#include "zh.h"
#include "language.h"

static int tool_i;

// ---- Tools and the extra tools: a scrolling Tools list; Signal graph, Tone scan, Morse; the repeater helpers
// (reverse, talkaround) as Tools rows.

enum { T_GRAPH, T_TONE, T_REV, T_TALK, T_MORSE, T_SMETER, T_WAYPT, T_DTMF, T_NET, T_TRACK, T_FCOUNT, T_VOR, T_FIND, T_REF, T_LIGHT, T_SAVE, T_CLONE, T_CHECK, T_ABOUT, NTOOL };
static const ui_text_id_t tool_name[NTOOL] = {
	TXT_GRAPH_TITLE, TXT_TOOLS_TONE, TXT_VAL_REVERSE, TXT_VAL_TALKAROUND, TXT_TOOLS_MORSE,
	TXT_SMETER_TITLE, TXT_TOOLS_WAYPOINTS, TXT_DTMF_TITLE, TXT_TOOLS_NETWORK, TXT_TOOLS_TRACK,
	TXT_FCOUNT_TITLE, TXT_VOR_IDENT_TITLE, TXT_TOOLS_FIND, TXT_TOOLS_REFERENCE, TXT_TOOLS_LIGHT,
	TXT_TOOLS_SAVE, TXT_TOOLS_CLONE, TXT_TOOLS_RADIO_CHECK, TXT_TOOLS_ABOUT };	// (EA7JRS: WIRES-X, Reflectors and DMR check are in the DV tile, SSDV images in IMAGES)
static void tool_row(int i, char *a, char *b)
{
	put_s(a, ui_tr(tool_name[i]));
	if (i == T_REV) put_s(b, radio_repeater_mode_get() == 1 ? ui_tr(TXT_VAL_ON) : ui_tr(TXT_VAL_OFF));
	else if (i == T_TALK) put_s(b, radio_repeater_mode_get() == 2 ? ui_tr(TXT_VAL_ON) : ui_tr(TXT_VAL_OFF));
	else put_s(b, ">");
}
void tools_list(void) { list_set(ui_screen_list(), NTOOL, tool_i, tool_row); }
void tools_draw(void)
{
	char t[80], *p = put_s(t, ui_tr(TXT_TOOLS_BATTERY_PREFIX));
	if (rv.battery_mv) { p = put_fix(p, rv.battery_mv / 10, 2); p = put_s(p, " V, "); p = put_u(p, rv.battery, 1, ' '); put_s(p, "%"); }
	else put_s(p, "--");
	list_draw(ui_screen_list(), ui_tr(TXT_TOOLS_TITLE), t);
}

// ---- EA7JRS (Copyright (C) 2026 Manuel - EA7JRS): the DV home tile gathers the digital voice apps: P25 trunking,
// the reflectors, WIRES-X rooms and the DMR check. Back from each goes back to DV, on its row.
// 1.8.1zh (BI4BYF): Contacts joined the list (its tile left the apps grid), first on it now
static const struct { ui_text_id_t name, what; uint8_t app; } dv_apps[5] = {
	{ TXT_APP_CONTACTS, TXT_TOOLS_CONTACTS_DESC, A_CONTACTS },
	{ TXT_TOOLS_P25, TXT_TOOLS_P25_DESC, A_P25 }, { TXT_TOOLS_REFLECTORS, TXT_TOOLS_REFLECTORS_DESC, A_GW },
	{ TXT_TOOLS_WIRESX, TXT_TOOLS_WIRESX_DESC, A_WIRESX }, { TXT_TOOLS_DMR_CHECK, TXT_TOOLS_DMR_CHECK_DESC, A_DMRCHK } };
static void dvapp_row(int i, char *a, char *b) { put_s(a, ui_tr(dv_apps[i].name)); put_s(b, ">"); }
void dvapps_draw(void)
{
	if (ui_screen_list()->row != dvapp_row || ui_screen_list()->count != 5) list_set(ui_screen_list(), 5, 0, dvapp_row);
	list_draw(ui_screen_list(), ui_tr(TXT_TOOLS_DV_TITLE), ui_tr(dv_apps[ui_screen_list()->selected < 5 ? ui_screen_list()->selected : 0].what));
}
void dvapps_back(int app)	// back from one of DV's apps: DV, on that app's row
{
	int i = 0; while (i < 4 && dv_apps[i].app != app) i++;
	open_app(A_DV); list_set(ui_screen_list(), 5, i, dvapp_row); dvapps_draw();
}
// ---- EA7JRS (Copyright (C) 2026 Manuel - EA7JRS, PR #123): IMAGES, a home tile (the SSTV tile's place) with SSTV
// (receive and send) and SSDV (FSK packet images, out of Tools); Back from either comes back here, on its row ----
static const struct { ui_text_id_t name, what; uint8_t app; } img_apps[2] = {
	{ TXT_TOOLS_SSTV, TXT_TOOLS_SSTV_DESC, A_SSTV }, { TXT_TOOLS_SSDV, TXT_TOOLS_SSDV_DESC, A_SSDV } };
static void images_row(int i, char *a, char *b) { put_s(a, ui_tr(img_apps[i].name)); put_s(b, ">"); }
void images_draw(void)
{
	if (ui_screen_list()->row != images_row || ui_screen_list()->count != 2) list_set(ui_screen_list(), 2, 0, images_row);
	list_draw(ui_screen_list(), ui_tr(TXT_TOOLS_IMAGES_TITLE), ui_tr(img_apps[ui_screen_list()->selected < 2 ? ui_screen_list()->selected : 0].what));
}
void images_back(int app) { open_app(A_IMAGES); list_set(ui_screen_list(), 2, app == A_SSDV, images_row); images_draw(); }


void images_key(int k)
{
	if (k == K_UP || k == K_DOWN) { if (list_key(ui_screen_list(), k)) list_hint(ui_screen_list(), ui_tr(img_apps[ui_screen_list()->selected < 2 ? ui_screen_list()->selected : 0].what)); return; }
	if (k == K_OK || k == K_1 || k == K_2) { int i = k == K_OK ? ui_screen_list()->selected : k - K_1; if (i < 2) open_app(img_apps[i].app); }
}

void dvapps_key(int k)
{
	if (k == K_UP || k == K_DOWN) { if (list_key(ui_screen_list(), k)) list_hint(ui_screen_list(), ui_tr(dv_apps[ui_screen_list()->selected < 5 ? ui_screen_list()->selected : 0].what)); return; }	// (only the rows and the line under them)
	if (k == K_OK || (k >= K_1 && k <= K_5)) { int i = k == K_OK ? ui_screen_list()->selected : k - K_1; if (i < 5) open_app(dv_apps[i].app); }
}

void tools_key(int k)
{
	list_key(ui_screen_list(), k);
	tool_i = ui_screen_list()->selected;
	if (k != K_OK) return;
	switch (tool_i) {
	case T_GRAPH: open_app(A_RSSI); return;
	case T_TONE: open_app(A_TONE); return;
	case T_MORSE: open_app(A_MORSE); return;
	case T_CHECK: open_app(A_RADIOCHK); return;
	case T_REF: open_app(A_REF); return;
	case T_LIGHT: open_app(A_LIGHT); return;
	case T_CLONE: open_app(A_CLONE); return;
	case T_SMETER: open_app(A_SMETER); return;
	case T_WAYPT: open_app(A_WAYPT); return;
	case T_DTMF: open_app(A_DTMF); return;
	case T_NET: open_app(A_NET); return;
	case T_TRACK: open_app(A_TRACKAPP); return;
	case T_FCOUNT: open_app(A_FCOUNT); return;
	case T_VOR: open_app(A_VOR); return;
	case T_FIND: open_app(A_FIND); return;
	case T_ABOUT: ui_open_about(); return;
	case T_REV: case T_TALK: {
		int m = tool_i == T_REV ? 1 : 2;
		if (!radio_has_split()) { ui_toast(ui_tr(TXT_TOOLS_NO_SPLIT)); return; }
		radio_repeater_mode(radio_repeater_mode_get() == m ? 0 : m);
		list_row(ui_screen_list(), tool_i);
		ui_toast(radio_repeater_mode_get() == 1 ? ui_tr(TXT_TOOLS_REVERSE_ON) : radio_repeater_mode_get() == 2 ? ui_tr(TXT_TOOLS_TALK_ON) : ui_tr(TXT_TOOLS_REPEATER_NORMAL));
		return;
	}
	case T_SAVE: {
		if (!radio_is_vfo()) { ui_toast(ui_tr(TXT_TOOLS_NEEDS_VFO)); return; }
		int n = radio_save_vfo();
		if (n) { char t[80], *p = put_s(t, ui_tr(TXT_TOOLS_SAVED_CH_PREFIX)); put_u(p, (uint32_t)n, 1, ' '); ui_toast(t); }	// 1.1.3: says where it went
		else ui_toast(ui_tr(TXT_TOOLS_MEM_FULL));
		return;
	}
	}
}

// ---- 1.8.1zh (BI4BYF): the # hold's quick-action picker. 1.8.1zh (this round): a 3 x 3 grid of the key jobs,
// the nine asked-for ones first (their own page), then the rest of the list in its order. Up / Down / P1 / P2 move
// the selection, 1-9 run that cell of the page, 0 turns the page, OK runs the selected one, Back leaves
static const uint8_t qa_actions[] = {
	2, 4, 7, 10, 11, 12, 14, 24, 3,		// VFO / channel, dual watch, TX power, FM radio, GPS, APRS, the beacon, the channel edit, A/B
	1, 5, 6, 8, 9, 13, 15, 16, 17,		// the rest of the job list, in its order
	18, 19, 20, 21, 22, 23 };
#define NQA ((int)(sizeof qa_actions / sizeof qa_actions[0]))
#define QA_PAGE 9
#define QA_NPAGES ((NQA + QA_PAGE - 1) / QA_PAGE)
static int qa_sel, qa_page;
// 1.8.1zh (this round): the words wrap inside their cell (up to three lines, ".." when more), never past its edge
#define QA_W 60
static int qa_wrap(const font_t *f, const char *s, char out[3][24])
{
	int n = 0;
	while (*s && n < 3) {
		while (*s == ' ') s++;
		if (!*s) break;
		int len = 0, sp = 0;
		const char *p = s;
		while (*p) {
			const char *q = p; uint32_t cp;
			int gb = zh_next(&q, &cp), cl = (int)(q - p);
			char t[24];
			if (len + cl > 22) break;
			memcpy(t, s, (size_t)(len + cl)); t[len + cl] = 0;
			if (len > 0 && gfx_text_w(f, t) > QA_W) break;
			len += cl; p = q;
			if (!gb && cp == ' ') sp = len;
		}
		if (!len) { const char *q = s; uint32_t cp; zh_next(&q, &cp); len = (int)(q - s); p = q; }	// one wide char alone
		if (*p && sp > 0 && sp < len) { len = sp; p = s + len; }
		memcpy(out[n], s, (size_t)len); out[n][len] = 0; n++;
		s = p;
	}
	if (*s && n == 3) {	// more than three lines: the last ends with ".."
		char *t = out[2]; int l = (int)strlen(t);
		while (l > 0 && (l + 2 >= 24 || gfx_text_w(f, t) + gfx_text_w(f, "..") > QA_W)) {
			l--;
			if (l > 0 && (uint8_t)t[l - 1] >= 0xA1) l--;
			t[l] = 0;
		}
		if (l + 2 < 24) { t[l] = '.'; t[l + 1] = '.'; t[l + 2] = 0; }
	}
	return n;
}
static void qa_cell(int i)	// cell i of the page, painted whole (the selected one in the selection's colours)
{
	int a = qa_page * QA_PAGE + i, sel = i == qa_sel;
	int x = 8 + (i % 3) * 70 - 3, y = 44 + (i / 3) * 62 - 3;
	if (a >= NQA) { gfx_fill(x, y, 66, 58, C_BG); return; }
	char b[32], lines[3][24];
	put_s(b, ui_setting_value(SET_SK1K, qa_actions[a]));
	int nl = qa_wrap(&f_small, b, lines);
	color_t card = sel ? C_SELBG : C_CARD, fg = sel ? C_SELTX : C_TEXT;
	int ty = (58 - nl * f_small.h) / 2;
	if (ty < 0) ty = 0;
	gfx_item_t it[3];
	for (int l = 0; l < nl; l++)
		it[l] = (gfx_item_t){ &f_small, (int16_t)(x + (66 - gfx_text_w(&f_small, lines[l])) / 2), (int16_t)(y + ty + l * f_small.h), fg, lines[l] };
	gfx_text_round(x, y, 66, 58, 10, card, C_BG, it, nl);
}
static void qa_run(int a) { ui_open_home(); ui_key_job(a); }	// home first, then the job runs there
void qa_list(void) { qa_sel = 0; qa_page = 0; }	// (A_QAPICK opens the grid: no list)
void qa_draw(void)
{
	app_title(ui_tr(TXT_QA_TITLE));
	for (int i = 0; i < QA_PAGE; i++) qa_cell(i);
	for (int p = 0; p < QA_NPAGES; p++)	// the pages' dots, where the app grid's are
		gfx_round(SAFE_W / 2 - QA_NPAGES * 6 + p * 12 + 3, 236, 6, 6, 3, p == qa_page ? C_TEXT : C_SEP, C_BG);
	gfx_text_box(&f_tiny, 0, 252, SAFE_W, 16, (SAFE_W - gfx_text_w(&f_tiny, ui_tr(TXT_QA_KEYS))) / 2, 2, ui_tr(TXT_QA_KEYS), C_DIM, C_BG);
}
void qa_key(int k)
{
	if (k == K_BACK) { ui_open_home(); return; }
	if (k == K_0) { qa_page = (qa_page + 1) % QA_NPAGES; qa_sel = 0; qa_draw(); return; }
	if (k >= K_1 && k <= K_9) { int i = qa_page * QA_PAGE + (k - K_1); if (i < NQA) qa_run(qa_actions[i]); return; }
	if (k == K_OK) { int i = qa_page * QA_PAGE + qa_sel; if (i < NQA) { qa_run(qa_actions[i]); return; } return; }
	int old = qa_sel;
	if (k == K_P2) qa_sel = (qa_sel + 1) % QA_PAGE;
	else if (k == K_P1) qa_sel = (qa_sel + QA_PAGE - 1) % QA_PAGE;
	else if (k == K_DOWN) qa_sel = (qa_sel + 3) % QA_PAGE;
	else if (k == K_UP) qa_sel = (qa_sel + QA_PAGE - 3) % QA_PAGE;
	else return;
	qa_cell(old); qa_cell(qa_sel);
}
