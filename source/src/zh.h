// SPDX-License-Identifier: GPL-3.0-or-later
// Simplified Chinese for WaveX DM-32 v1.8, external-font edition (BI1BIF style).
// Strings are GB2312 two-byte codes; glyphs come from a font pack in the data flash (0x748000, header "WXGF"):
// tier 13 px covers all of GB2312, tiers 11 and 16 px cover the characters the translations use and fall back to 13 px.
#pragma once
#include <stdint.h>
#include "gfx.h"

const char *zh_tr(const char *en);		// the Chinese text (GB2312) for an English UI string, or en (also when no pack)
int zh_next(const char **p, uint32_t *code);	// 1: GB2312 code (0xA1A1..0xF7FE) in *code; 0: single byte in *code
int zh_has(uint32_t gb);			// a glyph for this GB2312 code is available?
int zh_adv(const font_t *f, uint32_t gb);	// advance in px for this glyph in this font (0: none)
int zh_draw(const font_t *f, int x, int y, uint32_t gb, const color_t *lut);	// returns the next x
void zh_blend_row(color_t *row, int x, int w, const font_t *f, int gx, int fr, uint32_t gb, color_t fg);
int zh_mix(const font_t *f, const char *s);	// 1.8zh: the latin height to shrink to when s mixes Chinese in (0: none)
void zh_font_reset(void);			// the pack was written: reread its header and drop cached glyphs
int zh_font_ready(void);			// a valid external glyph pack is present
