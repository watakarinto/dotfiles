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
import shutil
import subprocess
import sys
from pathlib import Path

DOTFILES_DIR = Path(__file__).resolve().parent
HOME_DIR = Path.home()
BACKUP_DIR = HOME_DIR / ".dotbackup"

# ~/.dotfiles 直下にあってもシンボリックリンク対象から除外するもの
IGNORE_TARGETS = {
    ".git",
    ".gitignore",
    ".DS_Store",
    "install.py",
    "macos.sh",
    "README.md",
    "zshrc.local.example",
    ".config",  # .config は link_config_tree() で個別処理する
}
# Brewfile.common / .personal / .work / .lock.json など「Brewfile」で始まるものは
# install_brew() が個別に読むだけで $HOME に置く必要が無いため、全部除外する。
IGNORE_PREFIXES = ("Brewfile",)

# .config/ 配下でリンクしないサブディレクトリ（.gitignore の除外設定と同期すること）
CONFIG_IGNORE_SUBDIRS: frozenset[Path] = frozenset({
    Path("karabiner/automatic_backups"),
})

# .zshenv で設定した XDG パスに対応するディレクトリ（シェル起動前に存在している必要がある）
XDG_DIRS: list[Path] = [
    HOME_DIR / ".local/state/zsh",     # HISTFILE
    HOME_DIR / ".local/state/python",  # PYTHON_HISTORY
    HOME_DIR / ".local/state/less",    # LESSHISTFILE
    HOME_DIR / ".local/state/mysql",   # MYSQL_HISTFILE
    HOME_DIR / ".cache/npm",           # NPM_CONFIG_CACHE
]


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
        """既存のファイルや古いリンクを ~/.dotbackup へ安全に退避する。成功(または不要)ならTrue。"""
        if not (target.exists() or target.is_symlink()):
            return True

        # $HOME からの相対パスを保ったまま退避する。target.name だけだと
        # .config/mise/config.toml と .config/other/config.toml が両方
        # "config.toml" になり衝突するため。
        backup_target = BACKUP_DIR / target.relative_to(HOME_DIR)
        self._log("BACKUP", f"{target} -> {backup_target}")
        if self.dry_run:
            return True

        try:
            backup_target.parent.mkdir(parents=True, exist_ok=True)
            # 過去の同名バックアップが存在すれば事前削除して置換に備える
            if backup_target.exists() or backup_target.is_symlink():
                if backup_target.is_dir() and not backup_target.is_symlink():
                    shutil.rmtree(backup_target)
                else:
                    backup_target.unlink()
            shutil.move(str(target), str(backup_target))
            return True
        except OSError as e:
            print(f"  [ERROR] Failed to backup {target}: {e}", file=sys.stderr)
            return False

    def link(self, source: Path, target: Path) -> bool:
        """1つのファイル/ディレクトリに対してリンク処理を行う。成功(またはスキップ)ならTrue。"""
        # 1. 既に正しくリンクされているなら何もしない(早期リターン)
        if target.is_symlink() and target.readlink() == source:
            self._log("SKIP", f"{target} (already linked)")
            return True

        # 2. 既存ファイルが存在すればバックアップへ回す。失敗したら既存ファイルを
        #    危険に晒さないよう、ここでリンク処理自体を中断する。
        if not self.backup(target):
            return False

        self._log("LINK", f"{source} -> {target}")
        if self.dry_run:
            return True

        # 3. シンボリックリンクの作成(親ディレクトリが無ければ作る。.config/xxx/ 用)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(source)
            return True
        except OSError as e:
            print(f"  [ERROR] Failed to link {source}: {e}", file=sys.stderr)
            return False

    def link_config_tree(self, dotfiles_config_dir: Path, home_config_dir: Path) -> bool:
        """.config配下は他アプリの設定と同居するため、ディレクトリごとではなくファイル単位でリンクする。
        1つでも失敗したらFalseを返す。"""
        if not dotfiles_config_dir.exists():
            return True
        ok = True
        for source in sorted(dotfiles_config_dir.rglob("*")):
            if source.is_dir():
                continue
            rel = source.relative_to(dotfiles_config_dir)
            if any(rel.is_relative_to(d) for d in CONFIG_IGNORE_SUBDIRS):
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
                print(f"  [ERROR] Failed to create {d}: {e}", file=sys.stderr)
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
        result = subprocess.run(["bash", str(macos_script)], check=False)
        if result.returncode != 0:
            print(f"  [ERROR] macos.sh が失敗しました (exit code {result.returncode})", file=sys.stderr)
            return False
        return True

    def install_brew(self, profile: str) -> bool:
        """Brewfile.common (あれば常に) + Brewfile.<profile> (指定されていて、あれば) を
        順にインストールする。個人PC/会社PCで入れたいものが違う前提のため。
        brewが無い場合は静かにスキップする。失敗を握りつぶさないよう成否を返す。"""
        brew_cmd = (
            shutil.which("brew")
            or next(
                (p for p in ["/opt/homebrew/bin/brew", "/usr/local/bin/brew"] if Path(p).is_file()),
                None,
            )
        )
        if brew_cmd is None:
            print("  [SKIP] Homebrew (brew コマンド) が見つからないためスキップします", file=sys.stderr)
            return True

        names = ["Brewfile.common", *([f"Brewfile.{profile}"] if profile else [])]
        ok = True
        ran_any = False
        for name in names:
            brewfile = DOTFILES_DIR / name
            if not brewfile.exists():
                print(f"  [SKIP] {name} が見つからないためスキップします")
                continue
            ran_any = True
            print(f"=== brew bundle install ({name}) ===")
            if self.dry_run:
                print(f"  [DRY-RUN] run: brew bundle install --file {brewfile}")
                continue
            result = subprocess.run([brew_cmd, "bundle", "install", "--file", str(brewfile)], check=False)
            if result.returncode != 0:
                print(f"  [ERROR] {name} が失敗しました (exit code {result.returncode})", file=sys.stderr)
                ok = False

        if not ran_any:
            print("  [SKIP] Brewfile.common も Brewfile.<profile> も見つかりませんでした")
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

    # 2. .config/ 配下はファイル単位でリンク
    if not installer.link_config_tree(DOTFILES_DIR / ".config", HOME_DIR / ".config"):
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

