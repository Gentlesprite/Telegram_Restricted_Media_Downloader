# Build

!!! tip "Tip"
    It is **recommended** to use `Python==3.13.2` as the environment for this project, and to use a **virtual environment** to **avoid** adding unnecessary libraries, thereby **reducing** the output file size.

!!! warning "Build instructions for Windows"
    - **Building on Windows enables `--clang`**.
    - You need to install `Visual Studio` and check the `C++ Clang Compiler for Windows` component to provide `clang-cl`.
    - When downloading `Visual Studio`, pay attention to the version: the installed `LLVM`/`clang` version must be ≥ 19, because the `#embed` (C23) constant embedding used by Nuitka compilation is only supported from that version.
    - On `Windows`, `build.py` must be run in the **x64 Native Tools Command Prompt for VS**. `Nuitka` relies on the `MSVC` and `Windows SDK` build environment preconfigured in that command line.
    - Running in `CMD`/`PowerShell` will cause errors during compilation due to missing required environment variables, and `Nuitka` will no longer fall back to `gcc`/`zig` (the fallback is only triggered when `MSVC` cannot be detected at all).

The **prerequisites are the same** as [_"Running in a Production Environment"_](source.md).

Run the command:

```bash
python build.py
```
