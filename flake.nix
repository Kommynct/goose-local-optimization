{
  description = "Pinned Pi foundation and optional llama.cpp CPU and Vulkan builds";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/f13cc2263db2091fb4650f8029eb334455cbde33";
    llamaCpp = {
      url = "github:ggml-org/llama.cpp/d3178706c44cca43ac5f4c37b60715f9aa254938";
      flake = false;
    };
  };

  outputs = { self, nixpkgs, llamaCpp }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
        config = {
          allowUnfree = false;
          cudaSupport = false;
          rocmSupport = false;
        };
      };
      mkLlama = useVulkan:
        pkgs.callPackage (llamaCpp + "/.devops/nix/package.nix") {
          useBlas = false;
          useCuda = false;
          useMetalKit = false;
          useMpi = false;
          useRocm = false;
          useRpc = false;
          useSycl = false;
          inherit useVulkan;
          useWebUi = false;
          llamaVersion = "0.0.0-gd317870";
        };
    in
    {
      packages.${system} = rec {
        phase1 = pkgs.callPackage ./nix/phase1.nix { };
        llama-cpu = mkLlama false;
        llama-vulkan = mkLlama true;
        default = llama-vulkan;
      };
    };
}
