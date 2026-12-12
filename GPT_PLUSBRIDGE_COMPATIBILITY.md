# ADK 書籍サンプルの GPT と PlusBridge 対応調査

調査日 2026-11-22。対象は書籍サンプルのコミット `5cdd378`、Google ADK 2.2.0、ローカルの `PlusBridgeLlm`。GPT への接続には、PlusBridge の Sign in with ChatGPT による OAuth セッションを使う。

第2・3・5・9・10章は、テキスト生成、ローカル関数ツール、コールバックやエージェント連携を学ぶ範囲で GPT への切り替えに向いている。第6・7章もローカル実行に適しているが、それぞれ MCP／A2A の接続先が必要になる。第4章の Vertex AI RAG と第8章のクラウドデプロイは、PlusBridge での置き換えに適さない。第2・5・9・10章にも、元の挙動を再現するには別途対応が必要なサンプルがある。

## 章別の判定

「模擬確認」は、実際のサンプルを ADK Runner に読み込み、モデルを `PlusBridgeLlm` に差し替えて、模擬応答でリクエストとイベントの経路を確認したことを示す。

| 章 | GPT を使える範囲 | 条件・元の構成を使うべき箇所 | 確認 |
| --- | --- | --- | --- |
| [1 AIエージェントの全体像](samples/chapter01) | 天気・観光エージェント。モデルを差し替え、指示と関数を再利用できる。 | テキストと JSON の関数結果で完結する。 | 先行の模擬確認で両関数の実行と最終回答まで確認。 |
| [2 ADK](samples/chapter02) | FunctionTool、指示、状態、Sequential／Parallel／Loop など。複数の LLM エージェントがある例ではそれぞれのモデル指定を変更する。 | `tools/builtin_tools.py` の `google_search` と `BuiltInCodeExecutor` は Gemini 組み込み機能の実習。長時間ツール、承認後の再開、認証付きツールは個別検証が必要。 | `orchestration/sequential_pipeline.py` の3段を模擬確認。 |
| [3 Context Engineering と Agent Skills](samples/chapter03) | 静的・動的指示、状態、コールバック、テキストベースの Skills。 | Artifact を扱うコードのうち、バイナリや画像をモデルに直接渡す経路は現行アダプターの対象外。 | `instructions/static_instruction.py` と `support_agent/agent.py` のモデル呼び出しを模擬確認。スキルの実行は未検証。 |
| [4 Session・Memory・RAG](samples/chapter04) | ローカルのセッション／メモリと、通常の関数ツールを使う応答部分。SQL や Memory Bank はサービスとして構成でき、回答モデルと別に認証が必要。 | `memory_agent/agent.py` は Compaction の要約に別の `Gemini(...)` を使う。RAG 有効時の `VertexAiRagRetrieval` と、同ツールを使う `rag_corpora.py`／`knowledge_memory_integration.py` はモデル指定の差し替えだけでは動かない。 | ソース確認。ローカル環境に SQLAlchemy がなく、Runner の起動前に停止。 |
| [5 評価・ガードレール・HITL](samples/chapter05) | 通常のガードレールと人間承認の実装、経費エージェント。標準の評価設定はツール軌跡と回答一致を採点する。 | `expense_agent/agent.py` の `temperature=0` は OAuth 推論に送れない。Gemini のベースラインとの比較は GPT で取り直す。DLP／Firestore を使う例には引き続き Google Cloud が必要。 | ガードレールと経費エージェントのモデル呼び出しを模擬確認。採点や承認の往復は未検証。 |
| [6 MCP とツール統合](samples/chapter06) | ADK 側の `McpToolset` が公開する通常の関数宣言とテキスト／JSON の結果は構成上互換。MCP 接続や関数実行は ADK 側が担う。 | 画像などの結果形式は要対応。BigQuery／Cloud SQL／Spanner／Firestore の MCP Toolbox サンプルには接続先と権限が必要。 | `cli_basic.py` の宣言がアダプターに届くところを模擬確認。CLI 実行や MCP サーバーへの接続は行っていない。 |
| [7 A2Aマルチエージェント](samples/chapter07) | ローカルの経費・承認サーバーとオーケストレーターで、各 LLM エージェントのモデル指定を個別に変更できる。 | `RemoteA2aAgent` は相手サーバーのモデルを変更しない。A2A 認証とモデルの OAuth は別経路。A2A の SSE とモデルのトークン逐次配信も別で、PlusBridge は完了応答を返す。 | ソース確認。ローカル環境に `a2a-sdk` がなく、サーバーの起動前に停止。 |
| [8 Agent Engine と AgentOps](samples/chapter08) | `support_agent/agent.py` の問い合わせルーターをローカルで実行する範囲。 | Agent Engine、Cloud Run／GKE のデプロイ、セッション移行、監視は Google Cloud の実習。現行 PlusBridge はローカルのログイン済みユーザー、Secret Service、Node.js を前提とし、デプロイ先でそのまま実行できる構成ではない。 | ローカルのルーターを模擬確認。委譲先やクラウド実行は未検証。 |
| [9 設計原則とアンチパターン](samples/chapter09) | 設計レビュー、SequentialAgent、責務分割などのモデルを差し替えられる。評価対象名や期待値はモデル切り替え時に確認する。 | `principles/principle_10_cost_aware.py` は Gemini 用の単価表と `usage_metadata` を使用。現行アダプターはトークン使用量を ADK に渡さないため、この原価計算はそのまま再現できない。 | `design_review/agent.py` の3段を模擬確認。レビュー品質と評価値は未検証。 |
| [10 セキュリティとガバナンス](samples/chapter10) | `secure_agent/agent.py` のローカル会話、コールバックと権限判定の構成。 | `llm_based_detection.py` は `genai.Client` を直接呼び、Gemini 固有の推論設定を持つ。GPT 版には別実装と検出精度の再評価が必要。Secret Manager や Cloud Logging の例は Google Cloud の認証を使う。 | 無害なテキスト入力でモデル呼び出しを模擬確認。検出精度や外部サービスは未検証。 |

## Gemini を維持した方がよい実習

- **Gemini 組み込み機能（第2・4章）**。Google Search のグラウンディング、Gemini 側のコード実行、Vertex AI RAG の組み込み連携を学ぶ実習は元のモデルを使うと手順を再現できる。外部検索の結果をローカル関数からテキストで返す構成なら回答に GPT を使えるが、組み込み機能の実習とは実装が変わる。 [第2章の組み込みツール例](samples/chapter02/tools/builtin_tools.py) · [第4章の RAG 例](samples/chapter04/rag_corpora.py)
- **クラウド配備と監視（第8章）**。元の環境設定でデプロイするのが最短。配備先で GPT を使用する場合は、その環境に合う接続方式と認証を別途設計する必要がある。ローカルで GPT の会話が成立することから、クラウドでの運用可否は判断できない。 [第8章のデプロイ手順](samples/chapter08/README.md)
- **元の計測や判定の再現（第5・9・10章）**。評価データと採点方法は再利用できても、生成設定、応答、トークン集計、検出閾値はモデルと接続方式の影響を受ける。書籍の評価値や Gemini の分類器を再現する場合は元の構成を使い、GPT 自体の評価では新しいベースラインを取る。 [第5章の評価設定](samples/chapter05/eval/eval_config.json) · [第9章のコスト計算](samples/chapter09/principles/principle_10_cost_aware.py) · [第10章の分類器](samples/chapter10/llm_based_detection.py)

## 差し替えの範囲

PlusBridge のセットアップとサインインを済ませ、ADK 実行環境の `PYTHONPATH` に `plusbridge` ディレクトリを追加する。既存の `Agent(...)` に以下の変更を適用する。複数の LLM エージェントを含む例では、GPT を使うエージェントごとに設定する。

```python
from adk_plusbridge import PlusBridgeLlm

# Agent(...) の model 引数
model=PlusBridgeLlm(),
```

特定のモデルを選ぶ場合は、PlusBridge のモデル一覧で表示される `slug` を `PlusBridgeLlm(model="...")` に渡す。通常の Python 関数ツールは名前空間付きの Responses API 関数として変換される。接続先が OpenAI 側にあるホスト型 MCP と、ADK が接続して関数として公開する MCP は別の仕組み。現行アダプターが扱うのはテキストと JSON の関数結果で、Gemini Live、画像・音声・ファイルの変換、トークン単位の逐次配信は対象外。 [PlusBridge の手順](../../plusbridge/README.md#google-adk-から使う) · [ADK 2.2.0 のモデルインターフェイス](https://github.com/google/adk-python/blob/v2.2.0/src/google/adk/models/base_llm.py) · [ADK の MCP ツール](https://adk.dev/tools-custom/mcp-tools/) · [OpenAI のプラン利用経路の制約](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)

## 検証範囲

全10章の README とモデル設定・プロバイダー固有機能に関わるコードを確認した。今回の実行確認は ADK 2.2.0 の `InMemoryRunner` で、PlusBridge の呼び出し境界を固定のテキスト応答に置き換えたもの。第4・7章の不足依存は一時ディレクトリへのインストールを試したが、PyPI に対する名前解決が失敗した。実アカウントの GPT 推論、各モデルの応答品質、クラウド配備、外部サービスの接続は未検証。
