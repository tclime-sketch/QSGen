{
  description = "QSGen — visual Quickshell configuration generator";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAll = nixpkgs.lib.genAttrs systems;
    in {
      packages = forAll (system:
        let pkgs = import nixpkgs { inherit system; };
        in {
          default = pkgs.python3Packages.buildPythonApplication {
            pname = "qsgen";
            version = (builtins.fromTOML (builtins.readFile ./pyproject.toml)).project.version;
            src = self;
            pyproject = true;
            build-system = [ pkgs.python3Packages.setuptools ];
            dependencies = with pkgs.python3Packages; [ pyside6 jinja2 ];
            nativeBuildInputs = [ pkgs.qt6.wrapQtAppsHook ];
            dontWrapQtApps = true;
            preFixup = ''
              makeWrapperArgs+=("''${qtWrapperArgs[@]}")
            '';
            nativeCheckInputs = [ pkgs.python3Packages.pytestCheckHook ];
            preCheck = "export QT_QPA_PLATFORM=offscreen";
            pythonImportsCheck = [ "qsgen" ];
            postInstall = ''
              install -Dm644 packaging/qsgen.desktop $out/share/applications/qsgen.desktop
              install -Dm644 packaging/qsgen.svg $out/share/icons/hicolor/scalable/apps/qsgen.svg
              install -Dm644 src/qsgen/DarkShadowShell/LICENSE $out/share/licenses/qsgen/DarkShadowShell-MIT.txt
            '';
            meta = {
              description = "Visual Quickshell configuration generator";
              license = with pkgs.lib.licenses; [ mit ofl cc0 ];
              mainProgram = "qsgen";
              platforms = systems;
            };
          };
        });
      apps = forAll (system: {
        default = {
          type = "app";
          program = "${self.packages.${system}.default}/bin/qsgen";
        };
      });
      devShells = forAll (system:
        let pkgs = import nixpkgs { inherit system; };
        in {
          default = pkgs.mkShell {
            packages = [
              (pkgs.python3.withPackages (p: [ p.pyside6 p.jinja2 p.pytest p.ruff ]))
              pkgs.qt6.qtdeclarative pkgs.quickshell
            ];
          };
        });
    };
}
