# Build and run WolkaraForever

> Reviewed: 2026-11-24 · Source behavior: `0a38398`

This guide covers the mechanisms behind a WolkaraForever build: how the tree is assembled, the
three ways the runtime can execute an application, and the commands that build, install, run,
and package the app. Read [Install WolkaraForever](INSTALLATION.md) first if you only want the
supported install path.

Every command below runs from the repository root. The engine is vendored at `platform/` and is
never edited by hand; `wolkaraforever/tools/` is the layer that prepares and drives it.

## How a build is assembled

`wolkaraforever/tools/prepare.sh` produces `build/platform/`:

1. `git archive HEAD:platform` exports the vendored engine as committed, so `platform/` stays
   byte-identical to upstream.
2. `wolkaraforever/tools/apply.sh` applies `wolkaraforever/patches/*.patch` and then copies the
   layer's files into the paths the engine's own build expects (`wolkaraforever/overlay.map`).
3. The engine's project generator runs **after** the overlay, so layer files that arrive with
   the overlay are compiled rather than silently resolved to nil at runtime.

The simulator suites that build their own fixture app (the touch, voice, controller, launcher
pages and add-on hub suites) run `prepare.sh` with `WOLKARA_PREPARE_REUSE=1`, which keeps an existing
`build/platform/` when nothing it is made from has changed (the committed `platform/`, every file
of ours outside it, the local signing values and the generator's environment), so a second suite
does not rebuild an identical tree. Builds, installs and packages never set it and always start
from a fresh tree.

`build/platform/` is ignored output and can be deleted at any time. Because the layer half comes
from the working tree, `prepare.sh` says so out loud when the tree is dirty; `validate.sh` refuses
to produce evidence on a dirty tree.

A command sequence, therefore, is always "prepare, then run the engine's own script on the
prepared tree". The wrappers in `wolkaraforever/tools/` do exactly that, which is why the engine
scripts under `build/platform/tools/` are never called directly for a normal build.

## Fork source and storage

Build the default `main` branch from this fork for the integrated CN, Standard touch
and Unicode fixes and their documentation. `jklock/wolkaraforever` remains the primary
upstream; fetching a new upstream revision is separate from reproducing a validated
source SHA. See Compatibility for the installed source and the later merge checks.

The checkout and its `build/` directory may live on an external SSD. Keep one stable
private `local.env` with the same signing team, bundle ID and Keychain group for
updates. Do not copy a different test app's identifiers onto an existing installation.

## C++ allocator ownership

A native application can replace C++ `operator new` and `operator delete`. Binding its own
imports to those operators is not enough: system-library string operations and C++ thread
cleanup can otherwise allocate with one implementation and release with another.

The build includes `wkOwnedCxx.dylib`, compiled from the pinned LLVM libc++ string and thread
sources and the builder's SDK. When the loader finds an application-provided scalar allocation
or release operator, it configures this module once with the same canonical pair. Covered
string and thread-local APIs then use that pair. The module exports only its C configuration
interface; its C++ definitions and allocation operators are hidden, so the launcher's existing
C++ objects and system-library bindings stay with the host. Application mappings and the module
remain alive for the process, including thread cleanup after the native entry point returns.

This is scoped API adaptation, not a replacement for every C++ library facility. A missing,
incompatible, or already-configured module refuses application entry. A program with no
replacement allocation operators continues through the system library. The pinned source,
license, and SDK version check are under `wolkaraforever/Cxx/`; the license is included in the
installed app. Updating the SDK requires revalidating the private thread ABI before changing
the version check. No game program, configuration, or store is modified by this adapter.

Run `wolkaraforever/tools/test_owned_cxx.sh` on an Apple Silicon Mac. Its independent native
control and old loader path must respectively pass and reproduce the ownership discrepancy;
the adapted path must pass string operations, multi-thread cleanup, future readiness, host
object survival, configuration guards, and ASan/UBSan. These checks are component-level Mac
evidence; iPhone game stability requires a separate test of the installed build.

## Unicode text and chat

Software keyboard characters with no ANSI key are retained as private queued text
commits. The host calls the active public text-input client in order between the
preceding keys and Return, once per commit; it does not invent a physical key for
Chinese, invoke a chat-send API, or retry messages. Both event polling and the
application-owned dispatcher support this path. ASCII and control keys retain their
key-event path. This lives in patch 0079 and requires an app update.

WolkaraRoue separately initializes its selected chat channel synchronously and
supports modern and legacy client UI APIs. Its cn.7 diagnostic distinguishes input,
Return, send attempts, self echo and display. See [chat diagnostics](SENDING_LOGS.md#chat-sends-nothing)
and [the measured result](../COMPATIBILITY.md#current-fork-status).

## Execution modes

The runtime can start an application's code in one of three ways. The mode is a device-side
choice stored by the app; a build can preselect it with `TOLKARA_MODE` in `local.env`, and a
development launch can override it for one run with `--execution-mode=`.

| Mode | What it needs | Where the code executes |
| --- | --- | --- |
| Developer service | Developer Mode, plus a one-time enrollment from a Mac so the iPad's own developer service prepares memory | The developer service's arena; the service detaches before any application code runs |
| Local signing | A page container derived from the application's code pages, signed with your own developer identity on a Mac, copied to the app's `Documents/LocalSigning/` | A signed page container (`SignedImage`) |
| External JIT | A JIT enabler that attaches at launch, prepares memory, and detaches again | The `DebuggerArena`; the runtime refuses guest entry while anything is still attached |

Before starting the game, Developer service proves that every byte of its reserved arena is zero.
It reads each region back over the debug wire in hex-encoded chunks and rejects any nonzero byte;
only after all of them pass does it write one zero byte at the start of each 16 KiB page and read
that back. A short, nonzero, or failed read stops preparation before the first page write.

Which build offers which mode:

| Build | Developer service | Local signing | External JIT |
| --- | --- | --- | --- |
| `Tolkara` (the app `install.sh` builds) | Yes | Yes | Shown as unavailable: not included in this build |
| `TolkaraDiagnostics` (the unsigned `.ipa`) | Shown as unavailable | Yes | Yes |

A launch starts the game the way the build was made: `install.sh` builds `Tolkara`, which starts
through the **Developer service**, and the unsigned package is built with **External JIT**
preselected. The route is stored on first use, so later launches do not ask, and the shipped home page
has no chooser. `TOLKARA_MODE` in `local.env` is what a build carries; a development launch can
override it for one run with `--execution-mode=`. The chooser and the library's **Execution Mode**
button belong to the development screens (`TolkaraDiagnostics` with a non-plain launch), not to the
app a user installs.

Each mode's own setup, and what to do when it is not ready, is in
[Install WolkaraForever](INSTALLATION.md) and in
[Use WolkaraForever](USING_WOLKARAFOREVER.md). Two limits are worth knowing before choosing:

- Local signing needs a container that matches the executable. A container built from the
  on-disk code is valid only for an application that does not rewrite its own code at launch;
  where it does, the container must come from a capture of the final code pages
  (`TOLKARA_CAPTURE`), which the tooling cannot produce for every application. A container that
  does not match stops the launch before more application code runs, and
  `Documents/native-guest.log` says why (`[signed-image] FATAL …`).
- External JIT needs the enabler at every launch and refuses guest entry while any debugger
  remains attached. It is a diagnostics route, not the supported integrated one.

## Build and install the app

```sh
cp local.env.example local.env     # once: DEVELOPMENT_TEAM, TOLKARA_BUNDLE_ID
wolkaraforever/tools/install.sh
```

`install.sh` runs six numbered stages and stops on the first failure:

0. **Guard** — refuses to install while the app or the game is running. Replacing the app
   underneath a live client corrupted its update index once; `--replace-running` stops it
   cleanly first, and `--force-kill` is the explicit escalation that is never implied.
1. **Prepare** — `wolkaraforever/tools/prepare.sh`.
2. **Build** — the engine's own `install.sh` on the prepared tree, which builds and signs our
   code only, then installs it. The wrapper relays a periodic line from the platform build log
   while Xcode works; it never kills a slow build. `--build-only` stops here and never touches
   the device, so a compile error costs nothing; with no iPad attached it builds for the generic
   iOS destination.
3. **After the install** — decided by `TOLKARA_MODE`
   (`wolkaraforever/tools/after_install.sh`): Developer service enrolls the developer service;
   Local signing checks that the page container for this build's executable is on the device;
   External JIT does nothing, because its enabler acts at launch. With no mode chosen, nothing
   is enrolled yet.
4. **Verify** — the device is asked to list the bundle.
5. **Return to the launcher** — the app is relaunched plainly, so an install never leaves a
   development status screen up.

Every build this toolchain produces carries this Mac's public trust roots, because the game
validates Battle.net's certificate against them and refuses every login without them
(`BLZ51900003`). `install.sh` and the `.ipa` packaging both refuse `TOLKARA_SYSTEM_ROOTS=NO`.

Installing replaces the app under the same bundle ID and keeps its data, so updating is the same
command again with the same `local.env`.

## Run it

```sh
wolkaraforever/tools/launch.sh              # the launcher, so its own checks run
wolkaraforever/tools/launch.sh --restart    # stop a running session cleanly first
wolkaraforever/tools/pilot.sh state         # what the device is doing right now
wolkaraforever/tools/pilot.sh cycle         # state, install, launch, wait, view
wolkaraforever/tools/device_log.sh          # Documents/native-guest.log
```

`launch.sh` refuses to launch while the app is already running rather than replacing the process,
and it records the newest client error file before launching so the run can be judged afterwards.
`--restart` sends SIGTERM and waits 20 seconds, then escalates to SIGKILL and waits again, so a
session that does not act on SIGTERM still closes its stores first where it can.

`pilot.sh` is the scripted version of the same loop and is deliberately willing to refuse:
`state`, `stop`, `install`, `launch`, `game`, `wait`, `view`, `crash`, `log`, `leave`, `return`,
`restore`, `selftest`, `controls`, `cycle`. Every command that launches records baselines first, so
"did it fail?" is answered by comparison — a new file in `Documents/World of Warcraft/_forever_/Errors/`
or a new crash report means the launch failed.
An idle launcher opened after a client `_exit` is distinguished from the old session
only when the log has the complete no-observer exit sequence and the latest client
report names a different PID from the running app. Missing or ambiguous evidence
keeps the live-session guard in place; logs are not rewritten for this classification.

For read-only diagnostics, `pilot.sh crash <report.ips>` also accepts an exact listed app
system-report filename, including CPU resource reports. Selecting a resource report does
not change crash counts or launch verdicts; see [Send logs](SENDING_LOGS.md).

## Run in the simulator

```sh
wolkaraforever/tools/run.sh sim                       # loader diagnostics
SIMULATOR=iphone wolkaraforever/tools/run.sh sim
TOLKARA_MODE=local-signing wolkaraforever/tools/run.sh sim
wolkaraforever/tools/run.sh device                    # the same loop on the iPad
```

`run.sh` prepares the tree and runs the engine's own run script, which builds the
`TolkaraDiagnostics` scheme, installs it, launches it, and captures console and crash logs.
Simulator runs resolve the device through `wolkaraforever/tools/simulators.sh`, so only the two
matrix simulators are accepted; `SIMULATOR=` cannot widen the matrix.

The engine's run script accepts an empty, `developer-service`, or `local-signing` `TOLKARA_MODE`.
External JIT is never passed to it: that route needs an enabler, not a simulator.

## Build in Xcode

```sh
wolkaraforever/tools/open_xcode.sh          # prepare, generate, open build/platform/Tolkara.xcodeproj
wolkaraforever/tools/generate.sh            # generate only
```

The project is generated disposable output — `generate.sh` rewrites it, so keep personal settings
in `local.env`. An Xcode build of the `Tolkara` scheme carries the generic compatibility libraries
(the same as `NATIVE_GUEST_SHIMS=GENERIC`), and its scheme starts the app without Xcode's
debugger, which must not stay attached to a game.

## Build the unsigned External JIT IPA

```sh
wolkaraforever/tools/package_altstore_ipa.sh            # verify, then build/ipa/wolkaraforever-unsigned.ipa
wolkaraforever/tools/package_ipa.sh [output.ipa]        # the engine's own packaging script
wolkaraforever/tools/verify_ipa.sh <ipa> [report]       # check one before it is sideloaded
```

The `.ipa` is `TolkaraDiagnostics`, built generic (one adapter per translated framework, no
particular application), unsigned, and with External JIT preselected. Only our own code goes in:
no application code, no signing team, no provisioning profile. It carries everything a source
build carries, including this Mac's public root certificates: the game validates Battle.net's
certificate against macOS's system roots, so a package without them cannot log in in any mode.
`package_ipa.sh` refuses `TOLKARA_SYSTEM_ROOTS=NO` and `verify_ipa.sh` refuses a package with no
root list, which is what keeps a sideloaded build and a build from your own Mac the same. Your
sideloading tool — or a JIT enabler it installs — signs the app with your own Apple ID and
provides the memory that External JIT needs.

`package_altstore_ipa.sh` refuses a dirty source tree and verifies the result before reporting
success; its default output is `build/ipa/wolkaraforever-unsigned.ipa`. A maintainer can publish
the same artifact for an existing tag with the manual **Experimental IPA** workflow, which builds
and verifies it the same way; nothing is built or published on a tag push. Both wrappers resolve a
relative output path from the repository root, so `build/ipa/wolkaraforever-unsigned.ipa` survives
the next `prepare.sh` and is the name the release workflow uploads. `package_ipa.sh` on its own
keeps the engine packager's default name, `Tolkara-unsigned.ipa`, in the repository root.

The app inside is `TolkaraDiagnostics.app` with External JIT preselected, and it appears on the
device as **Tolkara**. [Install the unsigned External JIT app](SIDELOADING.md) is the page a user
follows once they have the package: what the build can and cannot do, signing with their own Apple
ID, the JIT enabler each launch needs, and the failures worth recognising.

## Test devices

| Device | Kind | Requirement |
| --- | --- | --- |
| iPhone Duo | simulator | required for every change |
| iPad Pro 13-inch (M5) | simulator | required for every change |
| iPad Pro 12.9-inch (5th generation) | physical iPad | welcome, recorded, never a release blocker |

`wolkaraforever/tools/setup_simulators.sh --apply` creates at most those two simulators and never
deletes one. Do not create a simulator, and do not substitute a nearby device: a suite that cannot
find its matrix device fails and says so. A simulator result is not evidence about physical Metal,
authorization, or performance; say which device ran when you report a result.

## Run the suites

`wolkaraforever/tools/validate.sh` runs the suites on this Mac and writes a local report;
`--full` adds the slow platform suites and `--device` the iPad. `--group <name>` runs one part of
the same list (`mac`, `launcher`, `simulator` or `simulator-translation-addons`), so the parts can
run on separate machines at once.

On GitHub, the **Validate (manual)** workflow does exactly that: from the Actions tab, **Run
workflow** with a branch or tag, and each group runs on its own machine, side by side, with a
report per group in the run's summary. Each job's summary starts with `tested commit:` and the
commit it checked out, which is the one to quote for a pull request. The launcher group runs once per device there, each on
its own machine (`UI_POLICY_SIMULATORS` narrows the UI policy check to one device), because a
hosted machine booting both simulators stopped responding. When a launcher page differs from its
baseline there, the run keeps what that machine drew beside the baselines, as an artifact. A hosted machine
has 7 GB and 3 cores, and a booting simulator starts some 800 processes, so the workflow turns
off Spotlight, which was indexing the fresh disk during the boot. A machine can
still stop responding while it boots a simulator, and its job then ends "cancelled" with no
reason given; that is the machine, not a test, and **Re-run failed jobs** reruns just that job.
Each job logs its free memory, load and largest processes once a minute, so such a stop leaves a
trace. The workflow never runs by itself; it is never a required PR check. Pull requests instead
run two non-simulator jobs: the layer/documentation gate and the native regression suite. The iPad
rows are not part of any GitHub workflow, since they need the iPad. What differs on a hosted machine is set by
the workflow:

- `TOLKARA_SKIP_SIGNING_ENFORCEMENT=1`: GitHub's Macs run with System Integrity Protection off,
  so macOS does not enforce code signing there; the three platform tests that check that
  enforcement report skipped. On a normal Mac they run.
- The launcher pages are drawn in UTC everywhere (the fixture sets it), so their reviewed
  baselines match on any machine, whatever its time zone.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| `prepare.sh` says the tree is dirty | Expected while developing; commit before producing evidence. |
| `install.sh` refuses to replace the app | Exit the game normally, wait for saving, close Wolkara in the app switcher, then retry with the same configuration. |
| The build fails and nothing reached the iPad | Rerun with `--build-only` and read `build/platform/logs/install-*.log`. |
| Developer service is "not ready" | The enrollment is missing: run `wolkaraforever/tools/install.sh` again with `TOLKARA_MODE=developer-service`, which enrolls for you. |
| The app says a page container is missing | Build with `TOLKARA_MODE=local-signing`, or copy the container for this executable's SHA-256 into `Documents/LocalSigning/`. |
| The app says External JIT is unavailable | That is the `Tolkara` build. External JIT is offered by the unsigned `TolkaraDiagnostics` `.ipa`. |
| A simulator suite fails with `time limit: '…'` | That step (a compile, a boot, an install or a launch) hung, and the suite failed there rather than wait for ever. Nothing is killed: the message gives the hung process's pid, and it is left running for you to deal with (a hang is reported, never repaired). Rerun; a first boot and a compile get 15 minutes (`FIXTURE_COMPILE_LIMIT` for the compile), launching a fixture and checking that it is not already running `FIXTURE_LAUNCH_LIMIT` (300 by default), every other step `FIXTURE_STEP_LIMIT` seconds (300 by default). |
| A simulator suite fails with `fixture: … is already running on this simulator (pid …)` | A copy of that test app is still running, perhaps from a `--stay` session or an earlier run that hit its time limit. The suite leaves a running app alone rather than end it: quit it yourself, then run the suite again. |
| A `devicectl` call hangs | Lock the iPad, unlock it, confirm trust and Developer Mode, then rerun `wolkaraforever/tools/preflight.sh`. |

Read [Compatibility](../COMPATIBILITY.md) for the support boundary, and
[Security](../SECURITY.md) to report a vulnerability.

For a bounded Developer service crash investigation, prefix the installer with
`WOLKARA_HOST_DIAGNOSTICS=1`. This enables host counters and runtime-owned TLS
allocation/release metadata for that build; it is off by default. See
[host lifetime diagnostics](SENDING_LOGS.md#opt-in-host-lifetime-diagnostics).

## Prepared dynamic-code page probe

`wolkaraforever/tools/test_dynamic_code.sh` runs host-owned arm64 remapping fixtures
on the Mac, including repeated RW/RX transitions and adjacent-page preservation.
This does not establish iOS execution permission. On a signed device build,
`wolkaraforever/tools/launch.sh --local-code-remap-probe` runs the same owned fixture
in fresh memory prepared by Developer service before the helper detaches. It loads
no game image. Run only when the app is stopped; afterward use the normal pilot
stop/launch flow to restore the launcher. A successful memory API return alone
is not an execution pass: the fixture must return the expected values.

This is a diagnostic, not a guest-memory implementation. On the tested iPhone 17
(iOS 27.2.1, Developer service), remapping prepared pages to another address passed
the mapping API, but execution never returned and the process exited with `SIGBUS`.
Do not use `wk_code_remap` for guest `mprotect`. The original `--jit-probe` separately
confirmed that alias writes execute at the prepared address, but a direct RW-to-RX
transition is refused. See [the measured support boundary](../COMPATIBILITY.md).

`pilot.sh state` recognizes a complete host-only `--jit-probe` sequence even when
iOS ended the sample before a result line. It does not treat that trace as a live
game. Incomplete probe markers, guest linking/entry, a newer guest launch, or an
unreadable log retain the conservative live-session guard.
