# 👤 ペルソナ生成ツール（Persona Generator）

製品開発やマーケティングで使う **ペルソナ（架空の顧客像）** を、
統計データとローカル AI を組み合わせて自動で作る Web アプリです。

<!-- スクリーンショットを撮ったら docs/images/screenshot.png に保存して、下の行のコメントを外してください -->
<!-- ![アプリの画面](docs/images/screenshot.png) -->

## 特徴

- **統計データにもとづく基本情報**: 身長・体重・家族構成・年齢層ごとのメディア利用率を JSON にまとめ、重み付き抽選で現実的な人物の属性を作ります。
- **ローカル AI による人物像の生成**: [Ollama](https://ollama.com) で動く日本語 LLM が、基本情報から職業・性格・趣味・買い物のスタイル・1日の行動を描きます。データを外部に送りません。
- **ブラウザで操作**: Streamlit で作った 1 画面のアプリです。条件を選んでボタンを押すだけで使えます。
- **AI なしでも動作**: Ollama がなくても、基本情報の生成と出力は使えます。
- **PDF / Markdown / JSON で出力**: 日本語 PDF は OS に依存しないフォントで作成します。

## 画面の流れ

1. 性別・年齢層・メディア数を選ぶ（ランダムも可）
2. 「ペルソナを生成」を押す
3. 左に基本情報が、右に AI が書いた人物像がリアルタイムで表示される
4. PDF などでダウンロード可能

## 動かし方

### 必要なもの

- Python 3.10 以上
- （AI 機能を使う場合）[Ollama](https://ollama.com/download)

### 1. インストール

```powershell
git clone https://github.com/<あなたのユーザー名>/persona-generator.git
cd persona-generator
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux は source .venv/bin/activate
pip install -r requirements.txt
```

### 2. （任意）ローカル AI の準備

```powershell
ollama pull dsasai/llama3-elyza-jp-8b
```

モデルは約 5GB あります。ほかのモデル（例: `gemma3`、`qwen3`）を入れた場合も、画面のサイドバーで選べます。

### 3. 起動

```powershell
streamlit run app.py
```

ブラウザで http://localhost:8501 が開きます。

## 構成

```
.
├── app.py                 # Streamlit の画面
├── persona/
│   ├── generators.py      # 統計データから基本情報を作る
│   ├── ai.py              # Ollama で詳細な人物像を作る
│   └── pdf_export.py      # PDF 出力
├── data/                  # 統計データ（JSON）
│   ├── age.json           # 年齢層ごとのメディア利用率
│   ├── height.json        # 性別ごとの身長分布
│   ├── weight.json        # 性別ごとの体重分布
│   └── family.json        # 家族構成の割合
└── requirements.txt
```

## 技術スタック

| 分野 | 使用技術 |
|---|---|
| 言語 | Python |
| 画面 | Streamlit |
| AI | Ollama（ELYZA Llama-3 日本語 8B） |
| PDF | ReportLab |

## 開発の経緯

大学の講義で 開発したコンソールアプリ（Anaconda 環境）をもとに、次の点を作り直しました。

- 2 本に分かれていたスクリプトを 1 つの Web 画面にまとめた
- 「PDF に書き出す → 読み込んで RAG で検索」という流れをやめ、基本情報をプロンプトに直接入れる方式に変えた（ベクトル DB と埋め込みモデルが不要になった）
- Windows 専用フォントに依存していた PDF 出力を、どの OS でも動くようにした
- 入力ミスで止まる・BMI が切り捨てられる、などの不具合を直した

## データの出典

- e-stat 政府統計の総合窓口：https://www.e-stat.go.jp/dbview?sid=0003224177
- モバイル社会研究所：https://www.moba-ken.jp/project/lifestyle/20240826.html
- 厚生労働省「平成15年国民生活基礎調査の概況」：https://www.mhlw.go.jp/toukei/saikin/hw/k-tyosa/k-tyosa03/yougo.html

