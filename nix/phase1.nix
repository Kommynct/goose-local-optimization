{
  lib,
  runCommand,
  makeWrapper,
  closureInfo,
  pi-coding-agent,
  llama-cpp-rocm,
  bubblewrap,
  bash,
  coreutils,
  diffutils,
  findutils,
  gitMinimal,
  gnugrep,
  gnused,
  python3,
  rustc,
  stdenv,
  socat,
}:
let
  tools = [ bash coreutils diffutils findutils gitMinimal gnugrep gnused python3 rustc stdenv.cc socat ];
  closure = closureInfo { rootPaths = tools ++ [ pi-coding-agent ]; };
in
runCommand "pi-local-phase1"
  {
    nativeBuildInputs = [ makeWrapper ];
    meta = {
      description = "Isolated local Pi launcher and Phase 1 test runner";
      mainProgram = "phase1";
      license = lib.licenses.mit;
    };
  }
  ''
    mkdir -p "$out/bin" "$out/share"
    cp -r ${../phase1} "$out/share/phase1"
    cp -r ${../desktop} "$out/share/pi-local-desktop"
    makeWrapper ${python3}/bin/python3 "$out/bin/phase1" \
      --add-flags "-I $out/share/phase1/local.py" \
      --set PHASE1_CLOSURE ${closure}/store-paths \
      --set PHASE1_PATH ${lib.makeBinPath tools} \
      --set PHASE1_BWRAP ${bubblewrap}/bin/bwrap \
      --set PHASE1_LLAMA ${llama-cpp-rocm}/bin/llama-server \
      --set PHASE1_PI ${pi-coding-agent}/bin/pi \
      --set PHASE1_PYTHON ${python3}/bin/python3 \
      --set PHASE1_BASH ${bash}/bin/bash \
      --set PHASE1_GIT ${gitMinimal}/bin/git \
      --set PHASE1_SHELL_TOOLS ${lib.makeBinPath [ coreutils ]}
    makeWrapper "$out/bin/phase1" "$out/bin/pi-local" --add-flags launch
    for command in pi-local-low-priority update-pi-local benchmark-pi-local; do
      makeWrapper ${bash}/bin/bash "$out/bin/$command" \
        --add-flags "$out/share/pi-local-desktop/$command"
    done
  ''
