# dotfiles

macOS 開発環境を管理する dotfiles。シンボリックリンクで設定を各所へ同期し、個人PC・会社PCの差分を「共通 + ローカル」で吸収します。

## 設計方針

- **シンボリックリンク方式**: `~/.dotfiles/` に実体を置き、`$HOME` へシンボリックリンクを貼る。普段どおり `~/.zshrc` を直接編集するだけでよい(実体はリポジトリ側にある)
- **ホワイトリスト形式の** `.gitignore`: 「基本は全部無視、管理したいものだけ許可」
- **認証情報・キャッシュ・履歴は対象にしない**: `.ssh` `.claude.json` `.aws` のようなものは今後もこのリポジトリで一切扱わない
- **個人PC/会社PCの差分は「共通 + ローカル差分」で吸収する**: 差分のためだけに別のツールは導入しない

## ディレクトリ構成

```
~/.dotfiles/
├── install.py            # インストーラ(シンボリックリンク作成 + バックアップ)
├── .gitignore            # ホワイトリスト形式
├── README.md             # このファイル
├── zshrc.local.example   # ~/.zshrc.local のテンプレート
├── Brewfile.common / Brewfile.personal / Brewfile.work
├── .zshrc / .zshenv / .zprofile
├── .vimrc
├── .gitignore_global
└── .config/
    └── mise/  # など
```

## 個人PC・会社PCの運用

このリポジトリは「共通設定」だけを持ち、マシン固有の差分は以下の2つで吸収します。どちらも `~/.dotfiles/` の外に置く、**Gitで追跡しない**ファイルです。

### 1. シェルのローカル差分: `~/.zshrc.local`

会社PCでだけ必要なPATHやエイリアスは `~/.zshrc.local` に直接書きます。このファイルはリポジトリの外にあるので、Gitには一切乗りません。

### 2. Gitのuser/email と GitHub認証

`user.name`/`user.email` はコミット履歴に表示される名前・メールを決めるだけで、pushできるかどうかには影響しません。push認証はgh CLIが管理するHTTPSトークンで行われます。両者は別の仕組みなので、それぞれ設定が必要です。

### 3. 会社PCで絶対に管理しないもの

`.ssh` `.claude.json` に加えて、会社PC特有で以下も対象外です。

- `.aws` — AWS認証情報
- `.vpn` `.cisco` — VPN/社内セキュリティツールの設定
- `.emulator_console_auth_token` — Androidエミュレータの認証トークン

## Homebrewパッケージ管理

個人PC・会社PCで入れたいものが違う前提で、3つのBrewfileに分けます。

- `Brewfile.common` — 両方のPCに入れたいもの
- `Brewfile.personal` — 個人PCだけに入れたいもの
- `Brewfile.work` — 会社PCだけに入れたいもの

`brew bundle dump --force` は「今そのマシンに入っている全部」を1ファイルに書き出すコマンドなので、そのまま使うと2台分の内容が混ざります。最初の1回だけ `dump` で書き出して手作業で3ファイルに仕分け、以後は新しいツールを入れたときに該当ファイルへ手で追記する運用が確実です。

```bash
brew bundle dump --file=~/.dotfiles/Brewfile.dump-tmp --force
# → 中身を見ながら3ファイルに振り分けて、Brewfile.dump-tmp は削除する
```

`mas`(App Store CLI)を使えば、App StoreアプリもBrewfileに含められます。ただし新しいMacでは **App Store.appで1回だけ手動でApple IDにログイン**しておく必要があります。

## 新しいMacでセットアップする

**1. Homebrew をインストールする**

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**2. git のuser情報を設定する**

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"   # そのPC用のemail
```

**3. リポジトリを clone する**

```bash
git clone https://github.com/watakarinto/dotfiles.git ~/.dotfiles
```

**4. install.py を実行する**

`~/.dotfiles/` 内のファイルを `$HOME` へシンボリックリンクします。既存ファイルは `~/.dotbackup/` へ自動退避されます。

```bash
# 会社PC の場合
python3 ~/.dotfiles/install.py --dry-run --all work   # まず確認（変更なし）
python3 ~/.dotfiles/install.py --all work

# 個人PC の場合
python3 ~/.dotfiles/install.py --all personal
```

`--all work` は「シンボリックリンク作成 + `Brewfile.common` & `Brewfile.work` のインストール + macOS 設定適用」をまとめて実行するショートカットです。この時点で `gh` もインストールされます。

細かく分けて実行したい場合:

| オプション | 内容 |
|---|---|
| (なし) | シンボリックリンク作成のみ |
| `--brew work` / `--brew personal` | + Homebrew パッケージのインストール |
| `--macos` | + macOS defaults の適用（`macos.sh` を実行） |
| `--dry-run` | 実際の変更なしで確認（他オプションと併用可） |

**5. GitHub 認証を設定する**

```bash
gh auth login   # ブラウザでログイン(HTTPS を選択)
```

**6. ローカル差分ファイルを作る**

```bash
cp ~/.dotfiles/zshrc.local.example ~/.zshrc.local
# 必要に応じて編集
```

## mise / uv について

```bash
mise self-update      # mise本体の更新
mise cache clear      # キャッシュ全消去
mise cache prune      # 古いキャッシュだけ削除
mise prune            # 使っていないツールバージョンを削除
```

## $HOME 直下のキャッシュ・状態ファイルを整理する(XDG Base Directory)

「`.npm` `.cache` `.nuget` のような自動生成物をまとめたい」場合は **XDG Base Directory 仕様** が業界標準の答えです。4つの環境変数で散らばりがちなファイルの置き場所を集約します。

| 変数                | 用途                    | デフォルト            |
| ------------------- | ----------------------- | -------------------- |
| `XDG_CONFIG_HOME`   | 設定                    | `~/.config`          |
| `XDG_CACHE_HOME`    | キャッシュ(消えても困らないもの) | `~/.cache`      |
| `XDG_DATA_HOME`     | データ                  | `~/.local/share`     |
| `XDG_STATE_HOME`    | 履歴・ログ等の状態       | `~/.local/state`     |

**注意点**: OSやシェルが強制してくれる仕組みではなく、**各ツールが対応していて初めて効く**「お願いベース」の規約です。

- **環境変数を見るだけで従うツール**: 上記4つをexportするだけでOK
- **個別に指定が必要なもの**: `npm` は `NPM_CONFIG_CACHE` 等で個別指定。Python 3.13以降は `PYTHON_HISTORY` で履歴の置き場所を変更可
- **動かせないもの**: Docker Desktop は GUI が起動するたびに `~/.docker` を作り直すため実質固定。Flutter/Dart も公式対応なし

`.zshenv` に足す場合:

```zsh
# --- XDG Base Directory ---
export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"

# --- 履歴(状態データなので mv で実体を移してから設定する) ---
export HISTFILE="$XDG_STATE_HOME/zsh/history"
export PYTHON_HISTORY="$XDG_STATE_HOME/python/history"   # Python 3.13+
export LESSHISTFILE="$XDG_STATE_HOME/less/history"
export MYSQL_HISTFILE="$XDG_STATE_HOME/mysql/history"    # パスワード付きSQLが平文で残るため特に推奨

# --- npm ---
export NPM_CONFIG_CACHE="$XDG_CACHE_HOME/npm"
```

ディレクトリはセットアップ時に1回だけ作成する必要があります(`.zshenv` は全シェル起動のたびに読まれるので `mkdir -p` を書かない)。
`install.py` が自動で作成します（手動での `mkdir` は不要）。

## 日常の更新フロー

1. `~/.zshrc` など(実体は `~/.dotfiles/` 内)を直接編集する
2. `cd ~/.dotfiles && git status` で差分を確認
3. `git add -A && git commit -m "..." && git push`

## 管理対象ファイルを増やす手順

**通常のファイル($HOME直下に置くだけでよいもの)**

1. `mv ~/.foo ~/.dotfiles/` でファイルを移動
2. `.gitignore` に `!/.foo` を追記
3. `python3 ~/.dotfiles/install.py` を再実行してリンクを貼り直す
4. `git add -A && git status --short` で確認してcommit

**`.config/` 配下のファイル**

`.config` は管理対象外の設定が大量に同居するので、必要なファイルだけを個別に持ってきます。

```bash
mkdir -p ~/.dotfiles/.config/alacritty
mv ~/.config/alacritty/alacritty.toml ~/.dotfiles/.config/alacritty/
```

`.gitignore` に3行セットを追記(`.config/mise/` の欄を参考にしてください):

```
!/.config/alacritty/
/.config/alacritty/*
!/.config/alacritty/alacritty.toml
```

その後 `install.py` を再実行すればOKです。

## 今後の拡張候補

- `.claude` `.cursor` `.gemini` 等の中身を確認して、持ち運びたい設定ファイルだけ追加する
- GitHub Actionsで `install.py --dry-run` を複数OS上で実行するCIを追加する  
(実例: [yutkatさんの記事](https://qiita.com/yutkat/items/c6c7584d9795799ee164)、[melanmeg/dotfiles](https://github.com/melanmeg/dotfiles)の`docker-test/`)
