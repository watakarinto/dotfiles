export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"

export HISTFILE="$XDG_STATE_HOME/zsh/history"
export PYTHON_HISTORY="$XDG_STATE_HOME/python/history"  # Python 3.13+
export LESSHISTFILE="$XDG_STATE_HOME/less/history"
export MYSQL_HISTFILE="$XDG_STATE_HOME/mysql/history"   # SQLにパスワードが残る対策にも
export NPM_CONFIG_CACHE="$XDG_CACHE_HOME/npm"
export PUB_CACHE="$XDG_CACHE_HOME/pub"           # Flutter/Dart パッケージキャッシュ（~/.pub-cache）
export CP_HOME_DIR="$XDG_CACHE_HOME/cocoapods"   # CocoaPods キャッシュ（~/.cocoapods）
export GRADLE_USER_HOME="$XDG_DATA_HOME/gradle"  # Gradle ビルドキャッシュ（~/.gradle）
