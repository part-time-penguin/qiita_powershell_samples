# 麻雀フロントエンド（テスト用）

React + Vite で実装。バックエンドの Stream API（SSE + REST）に接続してゲームをプレイします。

## 起動方法（ローカル開発）

1. リポジトリルートでバックエンドを起動する:
   ```bash
   cd backend
   uvicorn api.app:app --reload --port 8001
   ```

2. フロントエンドを起動する:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   （デフォルトで http://localhost:8100）

3. ブラウザで http://localhost:8100 を開く。開いた時点で東風戦の卓が作られ、対局が始まる。

## 環境変数（ローカル開発）

**フロントエンド**

- `VITE_API_BASE`: バックエンドの URL（省略時は `http://localhost:8001`）
- `frontend/.env.example` をコピーして `frontend/.env` を作成し、必要に応じて変更してください。

**バックエンド**

- `backend/.env.example` を参考に `backend/.env` を任意で作成できます（省略時は CORS `*`）。
- 対局は同時に1局だけで、サーバー内のスレッドが動かし続けます。新しく開始すると前の対局は終了します。サーバーを再起動すると対局は消えます。

## 構成

- 左: ゲームエリア（卓情報・他3人・自分・操作選択）
- 右: ゲームログ（SSE の log イベントを時系列表示）
- 牌は Unicode 麻雀牌絵文字で表示
