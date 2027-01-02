// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>

void launcher_reset_selection(void);
void apps_draw(void);
void apps_key(int key);
// 1.8.1zh (this round): the home grid's icons and the dock's four slots are the user's (Settings > Display & sound)
void launcher_apply_saved(void);		// the mask and the slots from saved.x[205..210] (called at power-on)
int app_grid_n(void);				// how many tiles the apps grid has
const char *app_grid_name(int i);		// a tile's name
int app_grid_shown(int i);			// 1 the tile is shown on the home grid
void app_grid_toggle(int i);			// show / hide one tile (kept at once)
void app_grid_show_all(void);			// every tile shown (# on the page)
uint32_t app_user_hide(void);			// the user's hide mask over the apps grid (bit i hides apps[i])
void app_user_hide_set(uint32_t m);
const char *dock_slot_name(int k);		// a slot's current function name (built-in or chosen)
void dock_slot_step(int k, int dir);		// P1 / P2 through the candidates and the built-in one
void dock_slot_default(int k);			// back to the slot's built-in function (#)
