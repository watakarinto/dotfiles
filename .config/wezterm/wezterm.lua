local wezterm = require 'wezterm'
local config = wezterm.config_builder()

-- 画面のジリジリ防止（WindowsではDirectX、MacではMetalとして共通で賢く動く）
config.front_end = "WebGpu"

config.automatically_reload_config = true
config.font_size = 12.0
config.use_ime = true
config.window_background_opacity = 0.75
config.macos_window_background_blur = 20
-- タイトルバーの非表示
config.window_decorations = "RESIZE"

-- タブが一つしかない時に非表示
config.hide_tab_bar_if_only_one_tab = true
-- タブバーを同色に
config.window_frame = {
  inactive_titlebar_bg = "none",
  active_titlebar_bg = "none",
}
config.window_background_gradient = {
  colors = { "#000000" },
}
-- タブバーのボタンを非表示
config.show_new_tab_button_in_tab_bar = false
config.show_close_tab_button_in_tabs = false
-- タブ同士の境界線を非表示
config.colors = {
  tab_bar = {
    inactive_tab_edge = "none"
  }
}

wezterm.on("format-tab-title", function(tab, _, _, _, _, max_width)
  -- スタイル定義
  local style = tab.is_active and {
    bg     = "#2d3a2a",
    dot    = "#7fba74",
    text   = "#e0f0e0",
    weight = "Bold",
  } or {
    bg     = "rgba(255,255,255,0.04)",
    dot    = "#3d4d3d",
    text   = "#6b7b6b",
    weight = "Regular",
  }

  local title = wezterm.truncate_right(tab.active_pane.title, max_width - 4)

  return {
    { Background = { Color = style.bg } },
    { Foreground = { Color = style.dot } },
    { Text = " ● " },
    { Foreground = { Color = style.text } },
    { Attribute = { Intensity = style.weight } },
    { Text = title .. " " },
  }
end)

-- キーバインド（既定キーは活かしたまま、変更点だけ keybinds.lua で上書き追加する）
config.keys = require("keybinds").keys

return config
