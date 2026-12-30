# Capsule dependencies

Build recipes and patches for the third-party native code that JAG Studios' Capsule engine depends on. The engine
itself is not here. Each package is published to NuGet.org, built for Capsule and not supported for any other use.

| Folder | Package | Contents |
| --- | --- | --- |
| `sdl3/` | [JAG.Capsule.Native.SDL3](https://www.nuget.org/packages/JAG.Capsule.Native.SDL3) | The official SDL3 release with the fixes in `sdl3/patches/` |
| `shader-tools/` | [JAG.Capsule.ShaderTools](https://www.nuget.org/packages/JAG.Capsule.ShaderTools) | DXC and SPIRV-Cross, unpatched |

## Build one locally

`build.sh` builds a package's contents for the machine it runs on. It needs Git, CMake and a C++ toolchain, and on
Linux the packages that `.github/workflows/build.yml` installs. Delete `artifacts/` first after changing a ref or a patch.

```bash
bash build.sh sdl3 win-x64
dotnet pack sdl3 --output artifacts/packages -p:CapsuleRuntimes=win-x64
```

## Release a new version

1. Edit the upstream ref in `build.sh` and the `Version` in the package's project. SDL3's version is SDL's, and a
   fourth part counts repacks of the same release. A change to a patch bumps that part.
2. Run the workflow on the branch and download the `package` artifact it keeps for a week:

   ```bash
   gh workflow run build.yml --ref <branch> -f package=sdl3
   ```

3. Test that package in the engine. Before a shader-tools release, the engine's maintainers run its shader tests
   against the unpacked package, the folder that holds `tools/`, with `-p:CapsuleShaderToolsFolder=<unpacked tools>`.
4. Merge to `main`, then tag. The tag's version must equal the project's `Version`:

   ```bash
   git tag -a sdl3-<version> -m "SDL3 <version>"
   git push origin sdl3-<version>
   ```

   A `shader-tools-<version>` tag publishes the other package. NuGet.org never accepts the same version twice.

Publishing uses NuGet.org trusted publishing for `build.yml`. The Actions variable `NUGET_USER` names the NuGet.org
user profile that the policy's creator signs in with.

## Licence

The scripts are under the [MIT licence](LICENSE). Each patch is under the licence of the upstream it changes, which
is the zlib licence for SDL. Each package carries its upstream licences in `licenses/`.
