#!/usr/bin/env bash
set -euo pipefail

echo "=== macOS 設定を適用しています ==="

# ----- Dock -----
echo "  Dock..."
defaults write com.apple.dock orientation          -string "left"   # Dock を左側に配置
defaults write com.apple.dock magnification        -bool   true      # マウスオーバーで拡大
defaults write com.apple.dock largesize            -int    74        # 拡大時サイズ
defaults write com.apple.dock tilesize             -int    51        # アイコンサイズ
defaults write com.apple.dock mru-spaces           -bool   false     # Spaces を最近の使用順に並べ替えない

# ホットコーナー: 右下隅 = Quick Note (14)
defaults write com.apple.dock wvous-br-corner      -int    14
defaults write com.apple.dock wvous-br-modifier    -int    0

# ----- Finder -----
echo "  Finder..."
defaults write com.apple.finder ShowPathbar                    -bool   true     # パスバーを表示
# PfHm = ホームフォルダ。NewWindowTargetPath も必須（ないと古い macOS で効かない場合あり）
defaults write com.apple.finder NewWindowTarget                -string "PfHm"
defaults write com.apple.finder NewWindowTargetPath            -string "file://${HOME}/"
defaults write com.apple.finder FXDefaultSearchScope           -string "SCcf"   # 検索 = 現在のフォルダ
defaults write com.apple.finder FXEnableExtensionChangeWarning -bool   false    # 拡張子変更時の警告を無効

# ----- システム -----
echo "  システム..."
defaults write NSGlobalDomain NSCloseAlwaysConfirmsChanges             -bool  true        # 書類を閉じる時に未保存を確認
defaults write NSGlobalDomain NSAutomaticQuoteSubstitutionEnabled      -bool  false       # スマート引用符 OFF
defaults write NSGlobalDomain NSAutomaticDashSubstitutionEnabled       -bool  false       # スマートダッシュ OFF
defaults write NSGlobalDomain AppleInterfaceStyleSwitchesAutomatically -bool  true        # 時間帯でダーク/ライト自動切替
defaults write NSGlobalDomain com.apple.sound.beep.volume              -float 0.3852678   # アラート音量

# ----- トラックパッド -----
echo "  トラックパッド..."
# タップでクリック（有線・Bluetooth 両ドメインに設定）
defaults write com.apple.AppleMultitouchTrackpad Clicking                  -bool true
defaults write com.apple.driver.AppleBluetoothMultitouch.trackpad Clicking -bool true
# 3本指ドラッグ
# ※ macOS 12+ では Accessibility 配下に移動。下記が効かない場合は手動設定が必要:
#   システム設定 > アクセシビリティ > ポインタコントロール > トラックパッドオプション > ドラッグ > 3本指ドラッグ
defaults write com.apple.AppleMultitouchTrackpad TrackpadThreeFingerDrag                  -bool true
defaults write com.apple.driver.AppleBluetoothMultitouch.trackpad TrackpadThreeFingerDrag -bool true

# ----- カーソル速度 -----
echo "  カーソル速度..."
defaults write NSGlobalDomain com.apple.mouse.scaling    -float 3  # マウス速度（最大）
defaults write NSGlobalDomain com.apple.trackpad.scaling -float 3  # トラックパッド速度（最大）

# ----- メニューバー: バッテリー残量 -----
echo "  メニューバー..."
defaults write com.apple.controlcenter "NSStatusItem Visible Battery"  -bool true  # バッテリーをメニューバーに表示
defaults write com.apple.controlcenter BatteryShowPercentage           -bool true  # % 数値を表示

# ----- 反映 -----
echo "  Dock・Finder・SystemUIServer を再起動しています..."
killall Dock Finder SystemUIServer 2>/dev/null || true

echo ""
echo "=== 完了 ==="
echo ""
echo "【手動設定が必要な項目】"
echo "  1. ディスプレイ解像度: システム設定 > ディスプレイ > 解像度 > スペースを拡大"
echo "  2. AlDente 充電上限: AlDente アプリで 95% に設定"
echo "  3. 明るさ自動調整 OFF（sudo が必要）:"
echo "       sudo defaults write /Library/Preferences/com.apple.iokit.AmbientLightSensor \\"
echo "         'Automatic Display Enabled' -bool false"
echo "  4. 3本指ドラッグ（未適用の場合）:"
echo "       システム設定 > アクセシビリティ > ポインタコントロール > トラックパッドオプション"
