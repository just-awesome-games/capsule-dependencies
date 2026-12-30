"""Checks built shader tools on the host they were built for.

    python3 shader-tools/check.py <folder holding bin/, such as artifacts/shader-tools/tools/linux-x64>

Compiles check.hlsl to SPIR-V and DXIL, translates the SPIR-V to MSL, and calls each shared library once.
The first failure ends it with a message and exit code 1.
"""

import ctypes
import platform
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

SHADER = Path(__file__).resolve().with_name("check.hlsl")

# From dxcapi.h.
CLSID_DXC_COMPILER = uuid.UUID("73e22d93-e6ce-47f3-b5bf-f0664f39c1b0")
IID_IDXC_COMPILER3 = uuid.UUID("228b4687-5a6a-4730-900c-9702b2203f54")


def run(tool, output, *arguments):
    """Runs a tool and returns the bytes of the file it was asked to write."""
    try:
        result = subprocess.run([tool, *arguments], capture_output=True, text=True, errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired) as error:
        sys.exit(f"{tool} did not run: {error}")
    if result.returncode != 0 or not output.is_file():
        sys.exit(f"{tool} exited {result.returncode}:\n{result.stdout}{result.stderr}")
    return output.read_bytes()


def expect(condition, message):
    if not condition:
        sys.exit(message)


def load(path):
    # ctypes reports a missing library and one built for another architecture with the same exception.
    try:
        return ctypes.CDLL(str(path))
    except OSError as error:
        sys.exit(f"{path} did not load into {platform.machine()} Python: {error}")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    tools = Path(sys.argv[1]).resolve()
    if sys.platform == "win32":
        executable, library = "bin/{}.exe", "bin/{}.dll"
    else:
        executable, library = "bin/{}", "lib/lib{}." + ("dylib" if sys.platform == "darwin" else "so")
    dxc = tools / executable.format("dxc")
    spirv_cross = tools / executable.format("spirv-cross")

    with tempfile.TemporaryDirectory() as folder:
        spirv, dxil, msl = (Path(folder) / name for name in ("check.spv", "check.dxil", "check.metal"))
        compile_arguments = ("-T", "ps_6_0", "-E", "main", str(SHADER), "-Fo")

        code = run(dxc, spirv, "-spirv", *compile_arguments, str(spirv))
        expect(code[:4] == b"\x03\x02\x23\x07", "dxc wrote a file that is not SPIR-V.")
        print(f"SPIR-V: {len(code)} bytes")

        code = run(dxc, dxil, *compile_arguments, str(dxil))
        expect(code[:4] == b"DXBC" and b"DXIL" in code, "dxc wrote a file that is not a DXIL container.")
        print(f"DXIL: {len(code)} bytes")

        code = run(spirv_cross, msl, "--msl", str(spirv), "--output", str(msl))
        expect(b"#include <metal_stdlib>" in code and b"fragment " in code, "spirv-cross wrote no MSL fragment function.")
        print(f"MSL: {len(code)} bytes")

    compiler = ctypes.c_void_p()
    status = load(tools / library.format("dxcompiler")).DxcCreateInstance(
        CLSID_DXC_COMPILER.bytes_le, IID_IDXC_COMPILER3.bytes_le, ctypes.byref(compiler))
    expect(status == 0 and compiler.value, f"DxcCreateInstance returned {status & 0xFFFFFFFF:#010x}.")
    print("dxcompiler: created a compiler")

    version = [ctypes.c_uint() for _ in range(3)]
    load(tools / library.format("spirv-cross-c-shared")).spvc_get_version(*map(ctypes.byref, version))
    numbers = ".".join(str(part.value) for part in version)
    expect(any(part.value for part in version), f"spvc_get_version reported {numbers}.")
    print(f"spirv-cross-c-shared: C API {numbers}")


if __name__ == "__main__":
    main()
