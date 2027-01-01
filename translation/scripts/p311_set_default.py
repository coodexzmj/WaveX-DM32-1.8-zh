# -*- coding: utf-8 -*-
import io
roots = [r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/src',
         r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/work_pr311/base']
for root in roots:
    p = root + '/src/ui/language.c'
    s = io.open(p, encoding='utf-8', newline='').read()
    old = '''void ui_language_set(ui_language_t language)
{
    if ((unsigned)language >= UI_LANG_COUNT)
        language = UI_LANG_EN;

    uint8_t old = saved.x[LANGUAGE_BYTE];

    uint8_t updated = (uint8_t)(
        (old & ~LANGUAGE_MASK) |
        ((unsigned)language << LANGUAGE_SHIFT)
    );

    if (old != updated) {
        saved.x[LANGUAGE_BYTE] = updated;
        settings_dirty();
    }
}

ui_language_t ui_language_get(void)
{
    unsigned language =
        (saved.x[LANGUAGE_BYTE] & LANGUAGE_MASK)
        >> LANGUAGE_SHIFT;

    if (language >= UI_LANG_COUNT)
        return UI_LANG_EN;

    return (ui_language_t)language;
}'''
    new = '''// Stored value 0 = factory default; explicit choices are stored as language + 1 so a
// Chinese build can boot in Chinese out of the box while still allowing English to be chosen.
#ifdef ZH_DEFAULT
#define UI_LANG_DEFAULT UI_LANG_ZH
#else
#define UI_LANG_DEFAULT UI_LANG_EN
#endif

void ui_language_set(ui_language_t language)
{
    if ((unsigned)language >= UI_LANG_COUNT)
        language = UI_LANG_DEFAULT;

    uint8_t old = saved.x[LANGUAGE_BYTE];

    uint8_t updated = (uint8_t)(
        (old & ~LANGUAGE_MASK) |
        ((unsigned)language + 1u) << LANGUAGE_SHIFT
    );

    if (old != updated) {
        saved.x[LANGUAGE_BYTE] = updated;
        settings_dirty();
    }
}

ui_language_t ui_language_get(void)
{
    unsigned language =
        (saved.x[LANGUAGE_BYTE] & LANGUAGE_MASK)
        >> LANGUAGE_SHIFT;

    if (language == 0 || language - 1u >= UI_LANG_COUNT)
        return UI_LANG_DEFAULT;

    return (ui_language_t)(language - 1u);
}'''
    assert old in s, root
    s = s.replace(old, new, 1)
    io.open(p, 'w', encoding='utf-8', newline='').write(s)
    print('language.c default updated', root)

# build.sh: add -DZH_DEFAULT to CFLAGS
p = r'C:/Users/Zhang minjun/WorkBuddy/2026-12-11-20-58-37/dm32-wavex-zh/v18m/build.sh'
s = io.open(p, encoding='utf-8', newline='').read()
assert '-DZH_DEFAULT' not in s
s = s.replace('-Wall -Wextra', '-DZH_DEFAULT -Wall -Wextra', 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('build.sh -DZH_DEFAULT')
