// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>

void fm_init(void);
void fm_reset_view(void);
int fm_playing(void);
uint32_t fm_khz(void);		// 1.8.1zh: the frequency tuned, kHz (the home screen's "FM RADIO 100.0")
int fm_chip_status(void);
void fm_draw_part(int full);
void fm_redraw(void);
void fm_button(void);
void fm_toggle(void);
int fm_back(void);
void fm_key(int key);
void fm_status_refresh(void);
