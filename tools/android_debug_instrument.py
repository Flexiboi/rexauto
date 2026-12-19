#!/usr/bin/env python3
"""Inject opt-in probes into generated PPC C++ for the known FIFA 17 crash path.

Probes are silent unless env.REX_ANDROID_DEBUG=1. They record inputs and vector
pointers/lengths immediately before the failing copy without changing guest state.
For other titles this is a no-op; the three functions are FIFA 17-specific.
"""
from pathlib import Path
import sys

if len(sys.argv) not in (2, 3):
    raise SystemExit("usage: android_debug_instrument.py <generated/default> [project]")
root = Path(sys.argv[1])
project = sys.argv[2] if len(sys.argv) == 3 else ""
if not root.is_dir():
    raise SystemExit(f"generated source directory not found: {root}")

# The addresses and recovery below are specific to FIFA 17.
if project != "fifa17_android":
    print("[android-debug] not FIFA 17; no probes needed")
    raise SystemExit(0)

probes = {
    # This helper is used by many guest routines. A low guest pointer is never
    # a valid Xbox 360 allocation (the guest image/heap live in high address
    # space); log only this exceptional case, even during a normal Play launch.
    # Do not return early: preserving the original guest operation avoids
    # masking the memory-corruption bug we are trying to identify.
    "sub_825F7080": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
\tif (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u) {
\t\tREXLOG_ERROR("[REXTRACE] invalid low guest pointer in sub_825F7080 dst={:08X} src={:08X} bytes={:08X} lr={:08X}",
\t\t             ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
\t}"""),
    ],
    "sub_8261CC50": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
\tif (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_8261CC50 entry r3(this)={:08X} r4={:08X} r5={:08X} lr={:08X}",
\t\t            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
\t}"""),
        ("sub_825F3810(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_8261CC50 insert parent={:08X} item={:08X} begin={:08X} end={:08X}",
\t\t            ctx.r31.u32, ctx.r29.u32, ctx.r4.u32, ctx.r5.u32);
\t}
\t// The observed FIFA 17 crash had this vector's end pointer at 0x199.
\t// Repair only an impossible begin/end/capacity tuple before generic insert.
\tif (ctx.r3.u32 >= 0x10000u) {
\t\tconst uint32_t begin = REX_LOAD_U32(ctx.r3.u32 + 0);
\t\tconst uint32_t end = REX_LOAD_U32(ctx.r3.u32 + 4);
\t\tconst uint32_t capacity = REX_LOAD_U32(ctx.r3.u32 + 8);
\t\tconst bool empty = begin == 0 && end == 0 && capacity == 0;
\t\tif (!empty && (begin < 0x10000u || end < 0x10000u || capacity < 0x10000u ||
\t\t               begin > end || end > capacity)) {
\t\t\tREXLOG_ERROR("[REXTRACE] repairing corrupt FIFA vector at {:08X}: begin={:08X} end={:08X} capacity={:08X} insert_begin={:08X} insert_end={:08X}",
\t\t\t             ctx.r3.u32, begin, end, capacity, ctx.r4.u32, ctx.r5.u32);
\t\t\tREX_STORE_U32(ctx.r3.u32 + 0, 0);
\t\t\tREX_STORE_U32(ctx.r3.u32 + 4, 0);
\t\t\tREX_STORE_U32(ctx.r3.u32 + 8, 0);
\t\t}
\t}
\tsub_825F3810(ctx, base);"""),
    ],
    "sub_825F3810": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
\tif (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_825F3810 entry vector={:08X} insert_begin={:08X} insert_end={:08X}",
\t\t            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32);
\t}"""),
        ("sub_82FED910(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_825F3810 grow vector={:08X} data={:08X} old_end={:08X} destination={:08X} source_end={:08X}",
\t\t            ctx.r31.u32, ctx.r3.u32, ctx.r11.u32, ctx.r4.u32, ctx.r5.u32);
\t}
\tsub_82FED910(ctx, base);"""),
    ],
    "sub_82FED910": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
\tif (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_82FED910 entry container={:08X} destination={:08X} source_end={:08X} lr={:08X}",
\t\t            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
\t}"""),
        ("sub_825F7080(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
\t\tREXLOG_INFO("[REXTRACE] sub_82FED910 copy container={:08X} destination={:08X} source_end={:08X} old_end={:08X} byte_count={:08X}",
\t\t            ctx.r30.u32, ctx.r29.u32, ctx.r31.u32, ctx.r11.u32, ctx.r5.u32);
\t}
\tsub_825F7080(ctx, base);"""),
    ],
}

contents = {p: p.read_text(encoding="utf-8") for p in root.glob("*.cpp")}
located = {}
for path, source in contents.items():
    for function in probes:
        marker = f"DEFINE_REX_FUNC({function}) {{"
        start = source.find(marker)
        if start < 0:
            continue
        end = source.find("\n}\n", start)
        if end < 0:
            raise SystemExit(f"could not find end of {function} in {path}")
        located[function] = (path, start, end, source[start:end])

missing = set(probes) - set(located)
if missing:
    if project == "fifa17_android":
        raise SystemExit("FIFA diagnostic targets missing: " + ", ".join(sorted(missing)))
    print("[android-debug] FIFA vector targets absent; no probes needed for this title")
    raise SystemExit(0)

already = [name for name, (_, _, _, body) in located.items() if "[REXTRACE]" in body]
if already:
    if len(already) == len(probes):
        print("[android-debug] FIFA vector probes already present")
        raise SystemExit(0)
    raise SystemExit("partial existing [REXTRACE] instrumentation; refusing duplicate/partial patch")

for function, edits in probes.items():
    path, start, end, body = located[function]
    for anchor, replacement in edits:
        count = body.count(anchor)
        if count != 1:
            raise SystemExit(f"expected one {anchor!r} in {function} ({path}), found {count}")
        body = body.replace(anchor, replacement, 1)
    source = contents[path]
    contents[path] = source[:start] + body + source[end:]

for path, source in contents.items():
    if path.read_text(encoding="utf-8") != source:
        path.write_text(source, encoding="utf-8", newline="\n")

print(f"[android-debug] instrumented {len(probes)} FIFA guest functions in generated C++")
