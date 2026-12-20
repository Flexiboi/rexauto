#!/usr/bin/env python3
"""Inject opt-in probes into generated PPC C++ for the known FIFA 17 crash path.

Probes are silent unless env.REX_ANDROID_DEBUG=1. They record inputs and vector
pointers/lengths immediately before the failing copy without changing guest state.
For other titles this is a no-op; the six functions are FIFA 17-specific.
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
    "sub_825F7080": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
	// A zero-byte guest copy is always a no-op. The translated routine's
	// overlap path can otherwise enter its byte loop with size == 0.
	if (ctx.r5.u32 == 0) return;
	if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u) {
		REXLOG_ERROR("[REXTRACE] invalid low guest pointer in sub_825F7080 dst={:08X} src={:08X} bytes={:08X} lr={:08X}",
		             ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
	}"""),
    ],
    # This virtual callback is re-entered recursively on the corrupt FIFA
    # object graph. Bound recursion before the guest stack can run away.
    "sub_8261B700": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
	static thread_local uint32_t rexauto_recursion_depth = 0;
	if (rexauto_recursion_depth >= 32) {
		REXLOG_ERROR("[REXTRACE] stopping recursive FIFA callback in sub_8261B700 depth={} this={:08X}",
		             rexauto_recursion_depth, ctx.r3.u32);
		return;
	}
	struct RexAutoRecursionGuard {
		uint32_t& depth;
		explicit RexAutoRecursionGuard(uint32_t& value) : depth(value) { ++depth; }
		~RexAutoRecursionGuard() { --depth; }
	} rexauto_recursion_guard{rexauto_recursion_depth};"""),
    ],
    "sub_8261CC50": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
	if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_8261CC50 entry r3(this)={:08X} r4={:08X} r5={:08X} lr={:08X}",
		            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
	}"""),
        ("sub_825F3810(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_8261CC50 insert parent={:08X} item={:08X} begin={:08X} end={:08X}",
		            ctx.r31.u32, ctx.r29.u32, ctx.r4.u32, ctx.r5.u32);
	}
	// A previous recovery zeroed the vector fields and then let the generic
	// insert run. The next trace showed that insert dereferencing guest 0x1.
	// Do not feed an impossible vector to the generic grow/insert routine.
	if (ctx.r3.u32 >= 0x10000u) {
		const uint32_t begin = REX_LOAD_U32(ctx.r3.u32 + 0);
		const uint32_t end = REX_LOAD_U32(ctx.r3.u32 + 4);
		const uint32_t capacity = REX_LOAD_U32(ctx.r3.u32 + 8);
		const bool empty = begin == 0 && end == 0 && capacity == 0;
		if (!empty && (begin < 0x10000u || end < 0x10000u || capacity < 0x10000u ||
		               begin > end || end > capacity)) {
			REXLOG_ERROR("[REXTRACE] aborting insert for corrupt FIFA vector at {:08X}: begin={:08X} end={:08X} capacity={:08X} insert_begin={:08X} insert_end={:08X}",
			             ctx.r3.u32, begin, end, capacity, ctx.r4.u32, ctx.r5.u32);
			return;
		}
	}
	sub_825F3810(ctx, base);"""),
    ],
    "sub_825F3810": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
	if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_825F3810 entry vector={:08X} insert_begin={:08X} insert_end={:08X}",
		            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32);
	}"""),
        ("sub_82FED910(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_825F3810 grow vector={:08X} data={:08X} old_end={:08X} destination={:08X} source_end={:08X}",
		            ctx.r31.u32, ctx.r3.u32, ctx.r11.u32, ctx.r4.u32, ctx.r5.u32);
	}
	sub_82FED910(ctx, base);"""),
    ],
    "sub_82FED910": [
        ("REX_FUNC_PROLOGUE();", """REX_FUNC_PROLOGUE();
	if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_82FED910 entry container={:08X} destination={:08X} source_end={:08X} lr={:08X}",
		            ctx.r3.u32, ctx.r4.u32, ctx.r5.u32, static_cast<uint32_t>(ctx.lr));
	}"""),
        ("sub_825F7080(ctx, base);", """if (ctx.r3.u32 < 0x10000u || ctx.r4.u32 < 0x10000u || ctx.r5.u32 < 0x10000u) {
		REXLOG_INFO("[REXTRACE] sub_82FED910 copy container={:08X} destination={:08X} source_end={:08X} old_end={:08X} byte_count={:08X}",
		            ctx.r30.u32, ctx.r29.u32, ctx.r31.u32, ctx.r11.u32, ctx.r5.u32);
	}
	sub_825F7080(ctx, base);"""),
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
    raise SystemExit("FIFA diagnostic targets missing: " + ", ".join(sorted(missing)))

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
