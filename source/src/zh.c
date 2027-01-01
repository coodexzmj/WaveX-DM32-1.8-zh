// SPDX-License-Identifier: GPL-3.0-or-later
// Simplified Chinese for the WaveX DM-32 v1.8 interface: external glyph pack (BI1BIF style).
//
// The firmware's own fonts are 8-bit: one glyph per byte value. Chinese lives here instead of in the image:
// the translations are GB2312 byte strings (zh_data.h) and the glyphs sit in the data flash at FLASH_FONT
// (work/zhfont.bin: header "WXGF", one 16 px tier covering ALL of GB2312).
// gfx_text(), gfx_text_w() and gfx_text_row() call zh_tr() first and then hand any GB2312 two-byte code to this file;
// nothing in the UI modules changes. Without a pack (or a damaged header) zh_tr() returns the English and every
// GB2312 code is skipped, so the radio stays in English instead of drawing blanks.
//
// Glyphs are 2-bit coverage (4 grey levels: 0, 5, 10, 15 of 15), 4 pixels a byte, stride (w + 3) / 4, the same format
// the inline build used. The pack is read through flash_read() with a small direct-mapped cache (12 glyphs) because
// the data flash is a second SPI chip, not XIP.
//
// Sizing (2027-01): there is exactly one source tier, 16 px, and every draw scales DOWN to it from the latin cap
// height of the target font (f->asc - 1, capped at 16). Downscaling (box average) stays crisp; upscaling is what
// made mixed CJK/latin text look a size too big and blurry. So menu and channel names render Chinese at 16 px
// against a 19 px latin cap height: a notch smaller, never blurred.

#include "zh.h"
#include "zh_data.h"
#include "mini.h"
#include "flash.h"
#include "ui/language.h"

// 2-bit level -> 4-bit alpha the blend LUT expects
static const uint8_t zh_a4[4] = { 0, 5, 10, 15 };

#define ZH_SRC 16			// the pack's one glyph size (px)
#define ZH_GBYTES (ZH_SRC * 4)		// bytes per glyph
#define ZH_MIN 11			// smallest drawn size

static uint32_t zh_off;				// the glyph data offset inside the pack
static uint8_t zh_ok, zh_init_done;

#define ZH_CACHE 12
static struct { uint32_t addr; uint8_t d[ZH_GBYTES]; } zh_cache[ZH_CACHE];
static uint8_t zh_cache_next;

static uint16_t zh_rd16(const uint8_t *p) { return (uint16_t)(p[0] | p[1] << 8); }
static uint32_t zh_rd32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

// the pack header: "WXGF", version 1, slots(=7614), n16=0, n11=0, flags, off13(=the 16 px data), off16, off11, total, crc32
void zh_font_reset(void)
{
	uint8_t h[40];
	zh_init_done = 1; zh_ok = 0; zh_cache_next = 0; zh_off = 0;
	for (int i = 0; i < ZH_CACHE; i++) zh_cache[i].addr = 0;
	if (!flash_read(FLASH_FONT, h, sizeof h)) return;
	if (h[0] != 'W' || h[1] != 'X' || h[2] != 'G' || h[3] != 'F' || zh_rd32(h + 4) != 1) return;
	if (zh_rd16(h + 8) != 7614 || zh_rd16(h + 10) != ZH_NSUB || zh_rd16(h + 12) != ZH_NSUB) return;
	zh_off = zh_rd32(h + 16);
	if (zh_rd32(h + 28) > FLASH_FONT_END - FLASH_FONT) return;
	zh_ok = 1;
}
static void zh_need(void) { if (!zh_init_done) zh_font_reset(); }
static int zh_ready(void) { zh_need(); return zh_ok; }
int zh_font_ready(void) { return zh_ready(); }

// one code: GB2312 two-byte codes (first byte 0xA1..0xF7, second 0xA1..0xFE) or a single byte
int zh_next(const char **p, uint32_t *code)
{
	const uint8_t *s = (const uint8_t *)*p;
	if (s[0] >= 0xA1 && s[0] <= 0xF7 && s[1] >= 0xA1 && s[1] <= 0xFE) {
		*code = ((uint32_t)s[0] << 8) | s[1];
		*p += 2;
		return 1;
	}
	*code = s[0];
	*p += 1;
	return 0;
}

// The Chinese text for an English UI string, or the string itself. Exact match; the pairs are in strcmp order.
// With no glyph pack the English is returned: the radio must not print GB2312 codes it cannot draw.
const char *zh_tr(const char *en)
{
	if (ui_language_get() != UI_LANG_ZH || !zh_ready()) return en;
	int lo = 0, hi = ZH_NPAIR - 1;
	while (lo <= hi) {
		int mid = (lo + hi) >> 1;
		int c = strcmp(en, zh_pairs[mid].en);
		if (c == 0) return zh_pairs[mid].zh;
		if (c < 0) hi = mid - 1; else lo = mid + 1;
	}
	return en;
}

// GB2312 row base in the full-set grid, -1 when the code is not in GB2312
static int zh_rowbase(uint32_t gb, int *slot)
{
	int r = (int)(gb >> 8) - 0xA1, c = (int)(gb & 0xFF) - 0xA1;
	if (r < 0 || r >= 94 || c < 0 || c >= 94) return -1;
	uint16_t base = zh_row[r];
	if (base == 0xFFFF) return -1;
	if (slot) *slot = base + c;
	return 0;
}

// the glyph edge to draw at: one notch under the latin cap height, never above the 16 px source
static int zh_target(const font_t *f)
{
	int t = f->asc - 1;
	if (t > ZH_SRC) t = ZH_SRC;
	if (t < ZH_MIN) t = ZH_MIN;
	return t;
}

// 1.8zh (BI4BYF): the latin height to shrink to in a string that mixes Chinese in. The pack tops out at 16 px, so
// in f_med / f_big lines the latin stayed a size taller than the Chinese next to it ("上海2" read as two sizes).
// A mixed line draws every glyph at the drawn Chinese height instead (gfx.c shrinks the latin, box average, like
// the Chinese). Pure latin lines return 0 and draw as before.
int zh_mix(const font_t *f, const char *s)
{
	if (!zh_ready() || !f) return 0;
	const char *p = s;
	uint32_t cp;
	int mixed = 0;
	while (*p && !mixed) if (zh_next(&p, &cp) && zh_has(cp)) mixed = 1;
	if (!mixed) return 0;
	int E = zh_target(f);
	return E < f->asc ? E : 0;
}

// the glyph bytes, or 0 when the pack has no such glyph
static const uint8_t *zh_glyph(uint32_t gb)
{
	int slot;
	if (zh_rowbase(gb, &slot)) return 0;
	uint32_t addr = zh_off + (uint32_t)slot * ZH_GBYTES;
	for (int i = 0; i < ZH_CACHE; i++)
		if (zh_cache[i].addr == addr) return zh_cache[i].d;
	int c = zh_cache_next;
	zh_cache_next = (uint8_t)((c + 1) % ZH_CACHE);
	zh_cache[c].addr = 0;
	if (!flash_read(FLASH_FONT + addr, zh_cache[c].d, ZH_GBYTES)) return 0;
	zh_cache[c].addr = addr;
	return zh_cache[c].d;
}

// the 2-bit coverage at (tx, ty) when an E-sized draw of an s-sized glyph: box average when shrinking
// (antialiasing survives), nearest when 1:1. The pack is never drawn larger than 16 px, so no blur.
static uint8_t zh_sample(const uint8_t *b, int s, int E, int tx, int ty)
{
	int x0 = tx * s / E, x1 = (tx + 1) * s / E;
	int y0 = ty * s / E, y1 = (ty + 1) * s / E;
	if (x1 == x0) x1 = x0 + 1;
	if (y1 == y0) y1 = y0 + 1;
	int stride = (s + 3) / 4, sum = 0, cnt = 0;
	for (int y = y0; y < y1; y++)
		for (int x = x0; x < x1; x++) {
			uint8_t v = b[y * stride + (x >> 2)];
			sum += (v >> (6 - 2 * (x & 3))) & 3;
			cnt++;
		}
	return (uint8_t)((sum + cnt / 2) / cnt);
}

int zh_has(uint32_t gb)
{
	if (!zh_ready()) return 0;
	return zh_rowbase(gb, 0) == 0;
}

int zh_adv(const font_t *f, uint32_t gb)
{
	if (!zh_ready()) return 0;
	return zh_rowbase(gb, 0) == 0 ? zh_target(f) : 0;
}

int zh_draw(const font_t *f, int x, int y, uint32_t gb, const color_t *lut)
{
	if (!zh_ready()) return x;
	int E = zh_target(f);
	const uint8_t *b = zh_glyph(gb);
	if (!b) return x;

	color_t px[64];
	for (int row = 0; row < E; row++) {
		int yy = y + (f->h - E) / 2 + row;
		if (yy < 0 || yy >= SAFE_H) continue;
		int x0 = x, n = E, skip = 0;
		if (x0 < 0) { skip = -x0; n -= skip; x0 = 0; }
		if (x0 + n > SAFE_W) n = SAFE_W - x0;
		if (n <= 0 || n > 64) continue;
		for (int k = 0; k < n; k++)
			px[k] = lut[zh_a4[zh_sample(b, ZH_SRC, E, skip + k, row)]];
		disp_window(SAFE_X + x0, SAFE_Y + yy, n, 1);
		disp_push(px, (uint32_t)n);
	}
	return x + E;
}

// gfx_text_row() composes a list row in a RAM buffer, scanline by scanline, instead of calling gfx_text().
void zh_blend_row(color_t *row, int x, int w, const font_t *f, int gx, int fr, uint32_t gb, color_t fg)
{
	if (!zh_ready()) return;
	int E = zh_target(f);
	const uint8_t *b = zh_glyph(gb);
	if (!b) return;
	int r = fr - (f->h - E) / 2;
	if (r < 0 || r >= E) return;
	for (int k = 0; k < E; k++) {
		int px = gx + k - x;
		if (px < 0 || px >= w) continue;
		uint8_t q = zh_sample(b, ZH_SRC, E, k, r);
		if (q) row[px] = gfx_blend(fg, row[px], zh_a4[q]);
	}
}
