#!/bin/bash
# Build the Simplified Chinese WaveX DM-32 v1.8 image without make.
# Only the 2bpp Chinese layer is added (src/zh.c, src/zh.h, src/zh_data.h, three hooks in src/gfx.c);
# no original program logic, app or game is modified.
set -eu
cd "$(dirname "$0")"
BASE="$PWD"

if [ -n "${TC:-}" ]; then
  CC="$TC"
  [ -x "$CC" ] || CC="${TC}gcc"
else
  CC=$(find . -maxdepth 6 \( -name 'csky-elfabiv2-gcc' -o -name 'csky-elfabiv2-gcc.exe' \) 2>/dev/null | head -1)
  [ -n "$CC" ] || { echo "no csky toolchain found; set TC=/abs/path/bin/csky-elfabiv2-gcc" >&2; exit 1; }
  CC="$PWD/${CC#./}"
fi
OBJCOPY="${CC%gcc*}objcopy"
SIZE="${CC%gcc*}size"
echo "cc: $CC"
"$CC" --version 2>/dev/null | head -1

cd "$PWD/src"
CFLAGS="-mcpu=ck803s -Os -g -fno-unwind-tables -fno-asynchronous-unwind-tables -ffunction-sections -fdata-sections -DZH_DEFAULT -Wall -Wextra -Wno-unused-parameter -ffreestanding -fno-builtin -std=gnu11 -Isrc"
LDFLAGS="-nostdlib -nostartfiles -Wl,--gc-sections -Wl,-Map=build/wavex-dm32.map -T src/link.ld"

mkdir -p build
cat src/imbe/*.c > build/imbe_all.c
"$CC" -mcpu=ck803s -O2 -ffreestanding -std=gnu11 -w -Isrc/imbe -c -o build/imbe.o build/imbe_all.c

SRC=$(python "$BASE/../work/mk_src_v18.py")
[ -n "$SRC" ] || { echo 'no SRC in Makefile' >&2; exit 1; }
if [ -z "${NOZH:-}" ]; then echo "$SRC" | grep -q 'src/zh.c' || SRC=$(echo "$SRC" | sed 's#src/gfx.c#src/gfx.c src/zh.c#'); fi
echo "compiling $(echo $SRC | wc -w) files"
FAST="src/p25p2.c src/fsk4.c src/ysf.c src/ysftx.c src/conceal.c src/gfx.c"
rm -rf build/fast; mkdir -p build/fast
SLOW=""
for f in $SRC; do
  case " $FAST " in
    *" $f "*) o="build/fast/$(echo "$f" | tr "/" "_").o"
             "$CC" $CFLAGS -O2 -fno-tree-loop-distribute-patterns -Wno-maybe-uninitialized -c -o "$o" "$f" ;;
    *) SLOW="$SLOW $f" ;;
  esac
done
"$CC" $CFLAGS $LDFLAGS -o build/wavex-dm32.elf $SLOW build/fast/*.o build/imbe.o -lgcc
"$SIZE" build/wavex-dm32.elf

"$OBJCOPY" -O binary build/wavex-dm32.elf build/wavex-dm32.bin
python - <<'PY'
h = bytearray(b'\xff' * 256)
h[0:9] = b'BFUV32-V2'
h[0xFD:0x100] = b'END'
open('build/wavex-dm32-zh-baofeng.bin', 'wb').write(bytes(h) + open('build/wavex-dm32.bin', 'rb').read())
PY
ls -l build/wavex-dm32.bin build/wavex-dm32-zh-baofeng.bin
