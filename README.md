# Zwift Schedule Sync (Climb Portal & RoboPacer) 🚵‍♂️📅

[Zwift Insider](https://zwiftinsider.com/) から以下のスケジュールを自動スクレイピングし、Googleカレンダーなどに自動登録・定期同期するためのツールです。

- [Climb Portal スケジュール](https://zwiftinsider.com/climb-portal-schedule/)（月間・週間・デイリー）
- [RoboPacer サイクリングルートスケジュール](https://zwiftinsider.com/robopacer-schedule/)（全体まとめ版＋全14ペーサー別）

---

## 🌟 主な特徴

- **完全自動スクレイピング**: ZwiftInsiderから Climb Portal（当月＋翌月）と RoboPacer の最新予定を自動抽出。
- **2種類のGoogleカレンダー連携方式**:
  1. **【推奨】iCalendar (.ics) URL自動購読**: 面倒なAPI設定不要。GitHub Actionsで毎日自動更新されるURLを一度Googleカレンダーに登録するだけで、常に最新の予定が自動反映されます（AppleカレンダーやOutlookでも使えます）。
  2. **Google Calendar API 直接同期**: 既存のGoogleカレンダーに直接イベントを差し込み・重複防止同期。
- **柔軟な表示モード**:
  - **Climb Portal**:
    - `individual`（推奨）: 1日3件の個別終日イベント（月替わり・週替わり・日替わり）。カレンダー上で一目で登る山が分かり、検索も簡単です。
    - `consolidated`: 1日1件のまとめ終日イベント。カレンダーのマスをすっきり保ちたい方向け。
  - **RoboPacer**:
    - 全体まとめ版（`dist/zwift_robopacer.ics`）: 各期間の通しイベント（例: 月〜水は1本のバー）に全14人のルート一覧を収録。
    - ペーサー別（`dist/robopacer/<pacer>.ics`）: 特定のペーサーだけを購読したい方向け。
- **ボーナスXPや詳細リンク付き**: 週替わりクライムの獲得XP（例: `500 XP`）や各ルート・攻略記事のリンクを自動付与。

---

## 🚀 Googleカレンダーへの登録手順

### 【方法A】 URL購読方式（一番おすすめ・設定3分）

GitHub Actionsによってリポジトリ内の `.ics` ファイルが毎日自動更新されます。

1. **カレンダーURLを選ぶ**:

   #### Climb Portal
   - 個別表示（推奨）:
     ```text
     https://raw.githubusercontent.com/kurousa/zwift-climbportal-schedule-sync/main/dist/zwift_climb_portal.ics
     ```
   - 1日1件まとめ表示:
     ```text
     https://raw.githubusercontent.com/kurousa/zwift-climbportal-schedule-sync/main/dist/zwift_climb_portal_consolidated.ics
     ```

   #### RoboPacer
   - 全体まとめ版（全14人）:
     ```text
     https://raw.githubusercontent.com/kurousa/zwift-climbportal-schedule-sync/main/dist/zwift_robopacer.ics
     ```
   - ペーサー別（`dist/robopacer/<pacer>.ics`）:
     ベースURLは `https://raw.githubusercontent.com/kurousa/zwift-climbportal-schedule-sync/main/dist/robopacer/` です。

     | ペーサー | ペース | カテゴリ | ファイル名 |
     |---|---|---|---|
     | Sofia | 0.8 W/kg | D | `sofia.ics` |
     | Taylor | 1.0 W/kg | D | `taylor.ics` |
     | Cruz | 1.2 W/kg | D | `cruz.ics` |
     | Mochi | 1.4 W/kg | D | `mochi.ics` |
     | Bernie | 1.6 W/kg | D | `bernie.ics` |
     | Miguel | 1.8 W/kg | D | `miguel.ics` |
     | Dani | 2.0 W/kg | D | `dani.ics` |
     | Maria | 2.2 W/kg | D | `maria.ics` |
     | Betty | 2.4 W/kg | D | `betty.ics` |
     | Coco | 2.6 W/kg | C | `coco.ics` |
     | Yumi | 2.9 W/kg | C | `yumi.ics` |
     | Jacques | 3.2 W/kg | B | `jacques.ics` |
     | Genie | 3.7 W/kg | B | `genie.ics` |
     | Constance | 4.2 W/kg | A | `constance.ics` |

2. **Googleカレンダーに登録**:
   - PCのブラウザで [Googleカレンダー](https://calendar.google.com/) を開きます。
   - 左サイドバーの「**他のカレンダー**」の横にある「**＋**」をクリックします。
   - 「**URLから追加**」を選択します。
   - 上記の `.ics` のURLを貼り付け、「**カレンダーを追加**」をクリックします。

これだけで登録完了です！以後はGoogleカレンダーが自動的に定期同期（1日数回〜1日1回）してくれます。

---

### 【方法B】 Google Calendar API による直接同期

自分の特定のカレンダー（プライマリカレンダーや専用カレンダー）にAPI経由で直接イベントを書き込みたい場合の方法です。

#### 1. Google Cloud のセットアップ
1. [Google Cloud Console](https://console.cloud.google.com/) でプロジェクトを作成します。
2. **Google Calendar API** を有効化します。
3. 「認証情報」から **サービスアカウント** を作成し、JSONキーを発行・ダウンロードします（ファイル名を `service_account.json` として本プロジェクトのルートに配置）。
4. 登録先カレンダーの共有設定で、作成したサービスアカウントのメールアドレス（`xxx@xxx.iam.gserviceaccount.com`）に「予定の変更権限」を付与します。

#### 2. 同期コマンドを実行
```bash
# Climb Portal を同期
python main.py --sync-gcal \
  --calendar-id "your_calendar_id@group.calendar.google.com" \
  --service-account service_account.json

# RoboPacer を同期（全体まとめ版）
python main.py --target robopacer --sync-gcal \
  --calendar-id "your_robopacer_calendar_id@group.calendar.google.com" \
  --service-account service_account.json

# RoboPacer を特定ペーサーだけ個別同期
python main.py --target robopacer --pacers Coco,Yumi -m individual --sync-gcal \
  --calendar-id "your_robopacer_calendar_id@group.calendar.google.com" \
  --service-account service_account.json
```

---

## 💻 ローカル環境での使い方

### 1. セットアップ
Python 3.10以上が必要です。

```bash
# 仮想環境の作成
python3 -m venv .venv
source .venv/bin/activate

# 依存パッケージのインストール
pip install -r requirements.txt
```

### 2. スクラップ＆.icsファイルの生成
```bash
# Climb Portal: 個別イベント形式で出力（デフォルト: dist/zwift_climb_portal.ics）
python main.py

# Climb Portal: まとめイベント形式で出力
python main.py -m consolidated -o dist/zwift_climb_portal_consolidated.ics

# Climb Portal: 当月のみ（0ヶ月先まで）取得する場合
python main.py -n 0

# RoboPacer: 全体まとめ版＋全ペーサー別.icsを出力
python main.py --target robopacer -m consolidated -o dist/zwift_robopacer.ics --per-pacer-dir dist/robopacer

# RoboPacer: 特定のペーサーのみ抽出
python main.py --target robopacer --pacers Coco,Maria -m individual -o dist/zwift_robopacer_selected.ics

# 詳細なログを表示
python main.py -v
```

### コマンドラインオプション一覧
| オプション | 説明 | デフォルト |
|---|---|---|
| `--target` | 取得対象 (`climb-portal` または `robopacer`) | `climb-portal` |
| `-o`, `--output` | `.ics` ファイルの出力先パス | `climb-portal`: `dist/zwift_climb_portal.ics` / `robopacer`: `dist/zwift_robopacer.ics` |
| `-m`, `--mode` | イベント形式 (`individual` または `consolidated`) | `climb-portal`: `individual` / `robopacer`: `consolidated` |
| `-n`, `--months-ahead` | 先読みする月数（Climb Portalのみ、`0`=当月, `1`=当月+翌月） | `1` |
| `--calendar-name` | カレンダーの名称 | `Zwift Climb Portal` / `Zwift RoboPacer` |
| `--per-pacer-dir` | ペーサー別 `.ics` の出力ディレクトリ（RoboPacerのみ） | なし |
| `--pacers` | 抽出するペーサー名のカンマ区切り（RoboPacerのみ） | なし（全員） |
| `--sync-gcal` | Google Calendar APIに直接同期するフラグ | 無効 |
| `--calendar-id` | 同期先のGoogleカレンダーID | - |
| `--service-account` | サービスアカウントJSONのパス | - |
| `--dry-run` | 実際の書き込みを行わずテスト実行 | 無効 |
| `-v`, `--verbose` | デバッグログを表示 | 無効 |

---

## 🤖 GitHub Actions による自動定期同期

`.github/workflows/update-schedule.yml` により、毎日日本時間 午前3時（UTC 18:00）に自動でスクレイピングが実行され、Climb Portal と RoboPacer の最新スケジュールがリポジトリの `dist/` ディレクトリにプッシュされます。

### Google Calendar API 同期を GitHub Actions で行う場合
リポジトリの **Settings** > **Secrets and variables** > **Actions** に以下を登録してください：
- `GOOGLE_SERVICE_ACCOUNT_KEY`: サービスアカウントの JSON キー全文
- `GOOGLE_CALENDAR_ID`: Climb Portal 用の対象カレンダーID（任意）
- `GOOGLE_ROBOPACER_CALENDAR_ID`: RoboPacer 用の対象カレンダーID（任意）
- `GOOGLE_ROBOPACER_PACERS`: RoboPacer で特定ペーサーのみ個別同期したい場合のカンマ区切り名（任意、未設定なら全体まとめ版）

---

## 🧪 テストの実行

```bash
.venv/bin/python3 -m unittest discover tests
```

---

## 📄 ライセンス
MIT License
