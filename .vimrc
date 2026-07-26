" =========================================
"  最小限の vimrc
" =========================================

" ---------- 基本 ----------
set encoding=utf-8          " 文字コードを UTF-8 に統一
set nobackup                " バックアップファイルを作らない
set noswapfile              " スワップファイルを作らない
set hidden                  " 未保存バッファを裏に置ける
set backspace=indent,eol,start  " Backspace を何でも消せるように

" ---------- 表示 ----------
set number                  " 行番号を表示
set cursorline              " カーソル行をハイライト
set colorcolumn=120         " 120 桁目に目安線を引く
set scrolloff=5             " カーソル上下に常に 5 行の余白を確保
set list                    " 不可視文字（タブ・末尾スペース）を表示
set listchars=tab:▸\ ,trail:·  " タブを ▸、末尾スペースを · で可視化

" ---------- 検索 ----------
set hlsearch                " 検索結果をハイライト
set incsearch               " 入力しながらリアルタイム検索
set ignorecase              " 大文字・小文字を区別しない
set smartcase               " ただし大文字を含むときは区別する
" Esc 二回押しでハイライト消去
nnoremap <Esc><Esc> :nohlsearch<CR>

" F2 で行番号表示の ON/OFF をトグル（ターミナルからコピーするとき便利）
nnoremap <F2> :set number! relativenumber!<CR>

" ---------- インデント ----------
set expandtab               " タブを空白に展開
set tabstop=2               " タブ幅 2
set shiftwidth=2            " 自動インデントの幅 2
set smartindent             " 前の行に合わせて自動インデント

" ---------- シンタックスハイライト・配色 ----------
syntax enable               " シンタックスハイライトを有効化
filetype plugin indent on   " ファイルタイプごとにプラグイン・インデントを適用

" ターミナルが 256 色対応なら有効にする
if &t_Co >= 256
    set t_Co=256
endif

" 組み込みカラースキーム（好みで変更可）
"   明るい: morning / shine
"   暗い  : desert / pablo / torte / elflord
colorscheme desert

" ビジュアルモードの選択色を少し見やすく
highlight Visual cterm=NONE ctermbg=238 ctermfg=NONE

" 行番号列の色を落ち着かせる
highlight LineNr    ctermfg=243
highlight CursorLineNr ctermfg=214 cterm=bold

" 120 桁目の目安線の色
highlight ColorColumn ctermbg=235

" ---------- 補完・コマンドライン ----------
set wildmenu                " コマンドライン補完を強化（Tab で一覧表示）
set wildmode=list:longest   " 最長マッチまで補完してから一覧表示

" ---------- ステータスライン ----------
set laststatus=2            " ステータスラインを常に表示
set statusline=%f\ %m%r%=L%l/%L\ C%c\ [%{&ft}]
"              ↑ファイル名 ↑変更・読取専用フラグ ↑行/総行数 ↑列 ↑ファイルタイプ

" ---------- ファイルタイプ別インデント例 ----------
augroup FileTypeIndent
    autocmd!
    autocmd FileType html,css,javascript,typescript,json,yaml
        \ setlocal tabstop=2 shiftwidth=2
    autocmd FileType go
        \ setlocal noexpandtab tabstop=4 shiftwidth=4
    autocmd FileType python
        \ setlocal tabstop=4 shiftwidth=4   " Python は PEP8 準拠で 4
augroup END
