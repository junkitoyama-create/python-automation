# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## プロジェクト概要

Pythonで作る業務自動化ツール集。特定用途に限定せず、ファイル/データ処理、Web・API連携、社内システム連携など複数用途のスクリプト・ツールを想定している。プロジェクトは立ち上げ段階で、まだコードは存在しない。

## 環境構築

- パッケージ管理は `venv` + `pip` を使用する（uv/poetryではない）。
- 新しいマシンでのセットアップ:
  ```
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  ```
- 新しい依存ライブラリを追加したら `requirements.txt` に反映すること（`pip freeze > requirements.txt` 等）。

## テスト・Lint

未確定。最初のツールを実装するタイミングでテスト/Lintツール（例: pytest, ruff等）を選定し、このセクションに実行コマンドを追記すること。

## アーキテクチャ方針

- 各自動化ツールは目的ごとに独立したスクリプト/モジュールとして追加していく想定。ツールが増えてきたら、共通処理（認証、ログ、設定読み込みなど）を共有モジュールに切り出すことを検討する。
- ディレクトリ構成はまだ確立していない。最初の数個のツールを実装した段階で、実際の構成に合わせてこのセクションを更新すること。
