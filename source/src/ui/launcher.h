// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>

void launcher_reset_selection(void);
void apps_draw(void);
void apps_key(int key);
// 1.8.1zh (this round): the home grid's icons and the dock's four slots are the user's (Settings > Display & sound)
void launcher_apply_saved(void);		// the mask and the slots from saved.x (called at power-on)
uint32_t app_user_hide(void);			// the user's hide mask over the apps grid (bit i hides apps[i])
void app_user_hide_set(uint32_t m);		// (and the grid drawn again with it)
int app_grid_n(void);				// how many tiles the apps grid has
const char *app_grid_name(int i);		// a tile's name
int dock_cand_n(void);				// the dock slots' candidates
const char *dock_cand_name(int v);		// a candidate's name
uint8_t dock_slot_get(int k);			// a dock slot: 0xFF the built-in one, else a candidate index
void dock_slot_set(int k, uint8_t v);		// (kept at once)
