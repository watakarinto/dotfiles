# Homebrew 
eval "$(/opt/homebrew/bin/brew shellenv)"

# mise
eval "$(mise activate zsh)"

# uv
export PATH="/Users/wataree/local/bin:$PATH"

# Starship (ターミナル拡張)
eval "$(starship init zsh)"


# .zshrc.localが存在する場合は読み込む
[[ -f "$HOME/.zshrc.local" ]] && source "$HOME/.zshrc.local"
