#!/usr/bin/env python3
"""dotfiles installer

- ~/.dotfiles 以下のファイルを $HOME にシンボリックリンクする
- 既存ファイルは ~/.dotbackup 以下に「$HOME からの相対パスを保ったまま」退避してから上書きする
  (同名ファイルが違うディレクトリにあってもバックアップ先で衝突しないようにするため)
- .config/ 配下は他アプリの設定と同居するディレクトリなので、
  ディレクトリ全体ではなく「ファイル単位」でリンクする
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

DOTFILES_DIR = Path(__file__).resolve().parent
HOME_DIR = Path.home()
BACKUP_DIR = HOME_DIR / ".dotbackup"
APP_SUPPORT_DIR = HOME_DIR / "Library" / "Application Support"

# ~/.dotfiles 直下にあってもシンボリックリンク対象から除外するもの
IGNORE_TARGETS: set[str] = {
    ".git",
    ".gitignore",
    ".DS_Store",
    "__pycache__",
    "install.py",
    "macos.sh",
    "README.md",
    "zshrc.local.example",
}
# Brewfile.common / .personal / .work / .lock.json など「Brewfile」で始まるものは
# install_brew() が個別に読むだけで $HOME に置く必要が無いため、全部除外する。
IGNORE_PREFIXES = ("Brewfile",)

# .config/ 配下でリンクしないサブディレクトリ（.gitignore の除外設定と同期すること）
_KARABINER_IGNORE: frozenset[Path] = frozenset({
    Path("karabiner/automatic_backups"),
})

# (src, dst, ignore_subdirs) — link_config_tree でファイル単位にリンクするディレクトリ
# ここに追加するだけで IGNORE_TARGETS への登録も自動で行われる
TREE_LINKS: list[tuple[Path, Path, frozenset[Path]]] = [
    (DOTFILES_DIR / ".config", HOME_DIR / ".config",                    _KARABINER_IGNORE),
    (DOTFILES_DIR / "vscode",  APP_SUPPORT_DIR / "Code" / "User",       frozenset()),
    (DOTFILES_DIR / "vscode",  APP_SUPPORT_DIR / "Cursor" / "User",     frozenset()),
]
IGNORE_TARGETS |= {src.name for src, _, _ in TREE_LINKS}

# .zshenv で設定した XDG パスに対応するディレクトリ（シェル起動前に存在している必要がある）
XDG_DIRS: list[Path] = [
    HOME_DIR / ".local/state/zsh",     # HISTFILE
    HOME_DIR / ".local/state/python",  # PYTHON_HISTORY
    HOME_DIR / ".local/state/less",    # LESSHISTFILE
    HOME_DIR / ".local/state/mysql",   # MYSQL_HISTFILE
    HOME_DIR / ".cache/npm",           # NPM_CONFIG_CACHE
    HOME_DIR / ".cache/pub",           # PUB_CACHE
    HOME_DIR / ".cache/cocoapods",     # CP_HOME_DIR
    HOME_DIR / ".local/share/gradle",  # GRADLE_USER_HOME
]


_BREW_PATHS = ["/opt/homebrew/bin/brew", "/usr/local/bin/brew"]


def _find_brew() -> str | None:
    return shutil.which("brew") or next(
        (p for p in _BREW_PATHS if Path(p).is_file()), None
    )


def is_ignored(name: str) -> bool:
    return name in IGNORE_TARGETS or name.startswith(IGNORE_PREFIXES)


class Installer:
    """dry_run を毎回引数で渡す代わりにインスタンスへ持たせ、ログ出力も1箇所に集約する。"""

    def __init__(self, dry_run: bool) -> None:
        self.dry_run = dry_run

    def _log(self, verb: str, message: str) -> None:
        tag = f"DRY-RUN {verb}" if self.dry_run else verb
        print(f"  [{tag}] {message}")

    def backup(self, target: Path) -> bool:
        """既存ファイル・古いリンクを ~/.dotbackup へ退避する。成功(または不要)なら True。"""
        if not (target.exists() or target.is_symlink()):
            return True

        # target.name だけだと .config 配下の同名ファイルが衝突するため相対パスを保って退避する
        backup_target = BACKUP_DIR / target.relative_to(HOME_DIR)
        self._log("BACKUP", f"{target} -> {backup_target}")
        if self.dry_run:
            return True

        try:
            backup_target.parent.mkdir(parents=True, exist_ok=True)
            if backup_target.exists() or backup_target.is_symlink():
                if backup_target.is_dir() and not backup_target.is_symlink():
                    shutil.rmtree(backup_target)
                else:
                    backup_target.unlink()
            shutil.move(target, backup_target)
            return True
        except OSError as e:
            print(f"  [ERROR] バックアップ失敗 {target}: {e}", file=sys.stderr)
            return False

    def link(self, source: Path, target: Path) -> bool:
        """シンボリックリンクを1本張る。成功(またはスキップ)なら True。"""
        if target.is_symlink() and target.readlink() == source:
            self._log("SKIP", f"{target} (already linked)")
            return True

        # バックアップ失敗なら既存ファイルを守るためリンクも中断する
        if not self.backup(target):
            return False

        self._log("LINK", f"{source} -> {target}")
        if self.dry_run:
            return True

        try:
            target.parent.mkdir(parents=True, exist_ok=True)  # .config/xxx/ 用
            target.symlink_to(source)
            return True
        except OSError as e:
            print(f"  [ERROR] リンク失敗 {source}: {e}", file=sys.stderr)
            return False

    def link_config_tree(
        self,
        dotfiles_config_dir: Path,
        home_config_dir: Path,
        ignore_subdirs: frozenset[Path] = frozenset(),
    ) -> bool:
        """ディレクトリ配下をファイル単位でリンクする。1つでも失敗したら False。"""
        if not dotfiles_config_dir.exists():
            return True
        ok = True
        for source in sorted(dotfiles_config_dir.rglob("*")):
            if source.is_dir():
                continue
            rel = source.relative_to(dotfiles_config_dir)
            if any(rel.is_relative_to(d) for d in ignore_subdirs):
                continue
            target = home_config_dir / rel
            if not self.link(source, target):
                ok = False
        return ok

    def setup_dirs(self) -> bool:
        print("=== ディレクトリを作成しています ===")
        ok = True
        for d in XDG_DIRS:
            if d.exists():
                self._log("SKIP", f"{d} (already exists)")
                continue
            self._log("MKDIR", str(d))
            if self.dry_run:
                continue
            try:
                d.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                print(f"  [ERROR] ディレクトリ作成失敗 {d}: {e}", file=sys.stderr)
                ok = False
        return ok

    def run_macos(self) -> bool:
        macos_script = DOTFILES_DIR / "macos.sh"
        if not macos_script.exists():
            print("  [SKIP] macos.sh が見つからないためスキップします", file=sys.stderr)
            return True
        print("=== macOS defaults を適用しています (macos.sh) ===")
        if self.dry_run:
            print(f"  [DRY-RUN] run: bash {macos_script}")
            return True
        result = subprocess.run(["bash", macos_script], check=False)
        if result.returncode != 0:
            print(f"  [ERROR] macos.sh が失敗しました (exit code {result.returncode})", file=sys.stderr)
            return False
        return True

    def install_brew(self, profile: str) -> bool:
        """Brewfile.common + Brewfile.<profile> を順にインストールする。brew がなければスキップ。"""
        brew_cmd = _find_brew()
        if brew_cmd is None:
            print("  [SKIP] Homebrew (brew コマンド) が見つからないためスキップします", file=sys.stderr)
            return True

        candidate_names = ["Brewfile.common", *([f"Brewfile.{profile}"] if profile else [])]
        names = []
        for n in candidate_names:
            if (DOTFILES_DIR / n).exists():
                names.append(n)
            else:
                print(f"  [SKIP] {n} が見つからないためスキップします", file=sys.stderr)
        if not names:
            return True

        # .zprofile 未リンクの新 Mac でも brew が置く code 等が見つかるよう PATH に補完する
        env = os.environ.copy()
        env["PATH"] = f"{Path(brew_cmd).parent}:{env['PATH']}"

        ok = True
        for name in names:
            brewfile = DOTFILES_DIR / name
            print(f"=== brew bundle install ({name}) ===")
            if self.dry_run:
                print(f"  [DRY-RUN] run: brew bundle install --file {brewfile}")
                continue
            result = subprocess.run(
                [brew_cmd, "bundle", "install", "--file", brewfile],
                env=env, check=False,
            )
            if result.returncode != 0:
                print(f"  [ERROR] {name} が失敗しました (exit code {result.returncode})", file=sys.stderr)
                ok = False
        return ok


def main() -> None:
    parser = argparse.ArgumentParser(
        description="dotfiles installer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  python3 install.py                       # シンボリックリンクのみ
  python3 install.py --brew personal       # リンク + Brew (personal)
  python3 install.py --brew work           # リンク + Brew (work)
  python3 install.py --macos               # リンク + macOS defaults
  python3 install.py --all personal        # リンク + Brew (personal) + macOS defaults
  python3 install.py --dry-run --all work  # ドライラン（変更なしで確認）
""",
    )
    parser.add_argument("--dry-run", action="store_true",
        help="実際には変更せず、何が起きるかだけ表示する")
    parser.add_argument("--brew", nargs="?", const="", default=None, metavar="PROFILE",
        help="Brewfile.common (+ Brewfile.PROFILE) をインストール。例: --brew personal")
    parser.add_argument("--macos", action="store_true",
        help="macOS のシステム設定（defaults）を適用する (macos.sh を実行)")
    parser.add_argument("--all", nargs="?", const="", default=None, metavar="PROFILE",
        help="--brew PROFILE --macos のショートカット。例: --all personal")
    args = parser.parse_args()

    # --all は --brew + --macos の展開
    if args.all is not None:
        args.brew = args.all
        args.macos = True
    installer = Installer(dry_run=args.dry_run)

    print("=== Starting dotfiles setup ===")
    if args.dry_run:
        print("(dry-run モード: 実際の変更は行いません)")
    print()

    link_ok = True

    # 1. $HOME 直下に置くだけでよい単体ファイル/ディレクトリ
    for source in sorted(DOTFILES_DIR.iterdir()):
        if not is_ignored(source.name):
            if not installer.link(source, HOME_DIR / source.name):
                link_ok = False

    # 2. ツリーリンク（.config / VS Code / Cursor ほか）
    for src, dst, ignore in TREE_LINKS:
        if not installer.link_config_tree(src, dst, ignore):
            link_ok = False

    # 3. XDG ディレクトリ作成（.zshenv が参照するパスを事前に用意）
    print()
    dirs_ok = installer.setup_dirs()

    # 4. (任意) Homebrew のパッケージ復元
    brew_ok = True
    if args.brew is not None:
        print()
        brew_ok = installer.install_brew(args.brew)

    # 5. (任意) macOS defaults の適用
    macos_ok = True
    if args.macos:
        print()
        macos_ok = installer.run_macos()

    print()
    if link_ok and dirs_ok and brew_ok and macos_ok:
        print("=== Complete! ===")
        return

    problems = []
    if not link_ok:
        problems.append("一部のリンク処理")
    if not dirs_ok:
        problems.append("XDG ディレクトリ作成")
    if not brew_ok:
        problems.append("brew bundle install")
    if not macos_ok:
        problems.append("macOS defaults (macos.sh)")
    print(f"=== Complete (ただし{'、'.join(problems)}が失敗しています。ログを確認してください) ===")
    sys.exit(1)


if __name__ == "__main__":
    main()

