-- ====================================================================================
-- WezTerm キーバインド : Windows で Mac(Cmd) の操作感に寄せた「変更点だけ」
-- ====================================================================================
--
-- 方針:
--   WezTerm の既定キーはそのまま活かす(wezterm.lua で
--   disable_default_key_bindings は設定しない)。ここには「既定から変えた／
--   足したい部分」だけを書く。既定と同じものは書かない。
--   → 何をカスタムしたのか一目で分かり、管理しやすい。
--
-- 既定のまま使えるもの（＝ここには書かない）例:
-- -- コピー／貼付 Ctrl+Shift+C / Ctrl+Shift+V
-- -- 新規タブ   Ctrl+Shift+T  ／ 閉じる Ctrl+Shift+W（タブ全体）
-- -- タブ移動   Ctrl+Tab / Ctrl+Shift+Tab、Ctrl+PageUp/PageDown
-- -- タブ番号   Ctrl+Shift+1〜9
-- -- ペイン移動  Ctrl+Shift+矢印  ／ リサイズ Ctrl+Shift+Alt+矢印
-- -- ペインズーム Ctrl+Shift+Z
-- -- スクロール  Shift+PageUp / Shift+PageDown
-- -- フォント   Ctrl + / Ctrl - / Ctrl 0
-- -- 検索     Ctrl+Shift+F  ／ コマンドパレット Ctrl+Shift+P
-- -- 設定リロード Ctrl+Shift+R  ／ コピーモード Ctrl+Shift+X
-- -- 新規ウィンドウ Ctrl+Shift+N  ／ 全画面 Alt+Enter ／ 最小化 Ctrl+Shift+M
--   ※ 全一覧は `wezterm show-keys` で確認できる。
-- ====================================================================================

local wezterm = require 'wezterm'
local act = wezterm.action

-- 選択があればコピー、無ければ Ctrl+C(中断/SIGINT) をシェルへ送る(Mac の Cmd+C 感覚)。
-- コピー後は選択を解除するので、2 回目の Ctrl+C は中断になる。
local function copy_or_interrupt(window, pane)
  local sel = window:get_selection_text_for_pane(pane)
  if sel and sel ~= "" then
    window:perform_action(act.CopyTo 'ClipboardAndPrimarySelection', pane)
    window:perform_action(act.ClearSelection, pane)
  else
    window:perform_action(act.SendKey { key = 'c', mods = 'CTRL' }, pane)
  end
end

return {
  keys = {
    -- コピー & ペースト(Mac: Cmd+C / Cmd+V)※既定は Ctrl+Shift+C / V のみ
    { key = 'c', mods = 'CTRL', action = wezterm.action_callback(copy_or_interrupt) }, -- 選択時コピー ／ 未選択時は中断
    { key = 'v', mods = 'CTRL', action = act.PasteFrom 'Clipboard' },                  -- 貼り付け

    -- Shift+Enter で改行(Claude Code 等で送信されてしまう対策。Ctrl+J と同じ LF を送る)
    { key = 'Enter', mods = 'SHIFT', action = act.SendString '\n' },

    -- 新規タブ(Mac: Cmd+T)※既定は Ctrl+Shift+T のみ
    { key = 't', mods = 'CTRL', action = act.SpawnTab 'CurrentPaneDomain' },

    -- タブ番号ジャンプ(Mac: Cmd+数字)※既定は Ctrl+Shift+数字 のみ
    { key = '1', mods = 'CTRL', action = act.ActivateTab(0) },
    { key = '2', mods = 'CTRL', action = act.ActivateTab(1) },
    { key = '3', mods = 'CTRL', action = act.ActivateTab(2) },
    { key = '4', mods = 'CTRL', action = act.ActivateTab(3) },
    { key = '5', mods = 'CTRL', action = act.ActivateTab(4) },
    { key = '6', mods = 'CTRL', action = act.ActivateTab(5) },
    { key = '7', mods = 'CTRL', action = act.ActivateTab(6) },
    { key = '8', mods = 'CTRL', action = act.ActivateTab(7) },
    { key = '9', mods = 'CTRL', action = act.ActivateTab(-1) }, -- 末尾のタブ

    -- 閉じる(既定 Ctrl+Shift+W は「タブ全体」→「ペイン単位」に変更)
    { key = 'w', mods = 'CTRL|SHIFT', action = act.CloseCurrentPane { confirm = true } },

    -- ペイン移動(Vim風 HJKL)※既定の Ctrl+Shift+矢印 も併用可
    { key = 'h', mods = 'CTRL|SHIFT', action = act.ActivatePaneDirection 'Left' },
    { key = 'j', mods = 'CTRL|SHIFT', action = act.ActivatePaneDirection 'Down' },
    { key = 'k', mods = 'CTRL|SHIFT', action = act.ActivatePaneDirection 'Up' },
    { key = 'l', mods = 'CTRL|SHIFT', action = act.ActivatePaneDirection 'Right' },

    -- ペイン分割(既定の Ctrl+Shift+Alt+"/% を押しやすいキーに変更)
    { key = 'i', mods = 'CTRL|SHIFT', action = act.SplitVertical { domain = 'CurrentPaneDomain' } },   -- 縦分割(上下に積む)
    { key = 'o', mods = 'CTRL|SHIFT', action = act.SplitHorizontal { domain = 'CurrentPaneDomain' } }, -- 横分割(左右に並ぶ)
  },
}
