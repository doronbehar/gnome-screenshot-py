# Non-flake entry point, so `nix-build`, `nix-shell` and `nix run -f .` all see
# the same outputs as the flake does.
(
  import (
    let
      lock = builtins.fromJSON (builtins.readFile ./flake.lock);
      node = lock.nodes.flake-compat.locked;
    in
    fetchTarball {
      url = "https://github.com/NixOS/flake-compat/archive/${node.rev}.tar.gz";
      sha256 = node.narHash;
    }
  ) { src = ./.; }
).defaultNix
