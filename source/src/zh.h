// SPDX-License-Identifier: GPL-3.0-or-later
// Simplified Chinese for WaveX DM-32 v1.8: string table lookup plus 2bpp bitmap font drawn into the panel.
#pragma once
#include <stdint.h>
#include "gfx.h"

const char *zh_tr(const char *en);				// the Chinese text for an English UI string, or en itself
int zh_utf8(const char **p, uint32_t *cp);			// one UTF-8 code point, *p advanced
int zh_has(uint32_t cp);					// a glyph for this code point?
int zh_adv(const font_t *f);					// its advance in this font
int zh_draw(const font_t *f, int x, int y, uint32_t cp, const color_t *lut);	// returns the next x
void zh_blend_row(color_t *row, int x, int w, const font_t *f, int gx, int fr, uint32_t cp, color_t fg);
