{
  description = "Minimal gnome-screenshot CLI stand-in built on the XDG desktop portal";

  inputs = {
    nixpkgs.url = "https://channels.nixos.org/nixos-unstable/nixexprs.tar.xz";
    flake-compat = {
      url = "github:NixOS/flake-compat";
      flake = false;
    };
    gitignore = {
      url = "github:hercules-ci/gitignore.nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      nixpkgs,
      gitignore,
      ...
    }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = nixpkgs.lib.genAttrs systems;
      packageArgs = { inherit (gitignore.lib) gitignoreSource; };
    in
    {
      overlays.default = final: _prev: {
        gnome-screenshot-py = final.callPackage ./package.nix packageArgs;
      };

      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
        in
        rec {
          gnome-screenshot-py = pkgs.callPackage ./package.nix packageArgs;
          default = gnome-screenshot-py;
        }
      );
    };
}
